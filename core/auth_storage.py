"""Guest-by-default auth, pseudonymous IDs, PBKDF2 PIN hashing, and GDPR Rights (Art. 15/17/20)."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, MutableMapping, Protocol

from core.models import UserState

GUEST_USER_ID = "GUEST-SESSION"
PBKDF2_ITERATIONS = 100_000
SALT_BYTES = 16
PIN_PATTERN = re.compile(r"^\d{4}$")
USER_ID_PATTERN = re.compile(r"^USR-[0-9A-F]{4}-[0-9A-F]{4}$")


class StateStorageBackend(Protocol):
    """Minimal pseudonymous persistence contract storing zero real names or emails."""

    def save_account(
        self,
        user_id: str,
        pin_salt: str,
        pin_hash: str,
        state: UserState,
    ) -> None: ...

    def get_account(self, user_id: str) -> dict[str, Any] | None: ...

    def update_state(self, user_id: str, state: UserState) -> bool: ...

    def delete_account(self, user_id: str) -> bool: ...


class InMemoryStateStore:
    """Ephemeral in-RAM backend for tests and zero-disk cloud runs."""

    def __init__(self) -> None:
        self._records: dict[str, dict[str, Any]] = {}

    def save_account(
        self,
        user_id: str,
        pin_salt: str,
        pin_hash: str,
        state: UserState,
    ) -> None:
        self._records[user_id] = {
            "user_id": user_id,
            "pin_salt": pin_salt,
            "pin_hash": pin_hash,
            "state_json": state.model_dump_json(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

    def get_account(self, user_id: str) -> dict[str, Any] | None:
        rec = self._records.get(user_id)
        return dict(rec) if rec is not None else None

    def update_state(self, user_id: str, state: UserState) -> bool:
        if user_id not in self._records:
            return False
        self._records[user_id]["state_json"] = state.model_dump_json()
        self._records[user_id]["updated_at"] = datetime.now(timezone.utc).isoformat()
        return True

    def delete_account(self, user_id: str) -> bool:
        return self._records.pop(user_id, None) is not None


class SQLiteStateStore:
    """Optional $0.00 local SQLite / Turso-compatible pseudonymous state store."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS pseudonymous_users (
                    user_id TEXT PRIMARY KEY,
                    pin_salt TEXT NOT NULL,
                    pin_hash TEXT NOT NULL,
                    state_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def save_account(
        self,
        user_id: str,
        pin_salt: str,
        pin_hash: str,
        state: UserState,
    ) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO pseudonymous_users (user_id, pin_salt, pin_hash, state_json, updated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    pin_salt = excluded.pin_salt,
                    pin_hash = excluded.pin_hash,
                    state_json = excluded.state_json,
                    updated_at = excluded.updated_at
                """,
                (user_id, pin_salt, pin_hash, state.model_dump_json(), now),
            )
            conn.commit()

    def get_account(self, user_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT user_id, pin_salt, pin_hash, state_json, updated_at
                FROM pseudonymous_users
                WHERE user_id = ?
                """,
                (user_id,),
            ).fetchone()
        if row is None:
            return None
        return {
            "user_id": row[0],
            "pin_salt": row[1],
            "pin_hash": row[2],
            "state_json": row[3],
            "updated_at": row[4],
        }

    def update_state(self, user_id: str, state: UserState) -> bool:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            cur = conn.execute(
                """
                UPDATE pseudonymous_users
                SET state_json = ?, updated_at = ?
                WHERE user_id = ?
                """,
                (state.model_dump_json(), now, user_id),
            )
            conn.commit()
            return cur.rowcount > 0

    def delete_account(self, user_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute(
                "DELETE FROM pseudonymous_users WHERE user_id = ?",
                (user_id,),
            )
            conn.commit()
            return cur.rowcount > 0


def generate_pseudonymous_user_id() -> str:
    """Generate a random pseudonymous ID `USR-XXXX-XXXX` (GDPR Art. 4(5))."""
    part_a = uuid.uuid4().hex[:4].upper()
    part_b = uuid.uuid4().hex[:4].upper()
    return f"USR-{part_a}-{part_b}"


def validate_pin(pin: str) -> bool:
    """Validate that a passcode is strictly a 4-digit numeric string (`0000`–`9999`)."""
    return isinstance(pin, str) and bool(PIN_PATTERN.fullmatch(pin))


def hash_pin(pin: str, salt_hex: str | None = None) -> tuple[str, str]:
    """Hash a 4-digit PIN using 16-byte random salt + PBKDF2-HMAC-SHA256 (Art. 32)."""
    if not validate_pin(pin):
        raise ValueError("PIN must be exactly 4 numeric digits (0000-9999).")

    salt_bytes = bytes.fromhex(salt_hex) if salt_hex is not None else os.urandom(SALT_BYTES)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        pin.encode("utf-8"),
        salt_bytes,
        PBKDF2_ITERATIONS,
    )
    return salt_bytes.hex(), digest.hex()


def verify_pin(pin: str, salt_hex: str, expected_hash_hex: str) -> bool:
    """Verify a 4-digit PIN against its stored salt and PBKDF2 hash in constant time."""
    if not validate_pin(pin):
        return False
    _, computed_hash = hash_pin(pin, salt_hex=salt_hex)
    return hmac.compare_digest(computed_hash, expected_hash_hex)


def init_session_state(session: MutableMapping[str, Any]) -> UserState:
    """Initialize session state in Guest Mode by default (GDPR Art. 25(2), Art. 11)."""
    if "user_state" not in session or not isinstance(session["user_state"], UserState):
        session["user_state"] = UserState(user_id=GUEST_USER_ID, is_guest=True)

    state: UserState = session["user_state"]
    session.setdefault("is_guest", state.is_guest)
    session.setdefault("user_id", state.user_id)
    session.setdefault("onboarding_completed", False)
    session.setdefault("context_confirmed", False)
    session.setdefault("pending_new_user_id", None)
    session.setdefault("active_nav", "Letters")
    session.setdefault("m1_redaction_report", None)
    session.setdefault("m1_edited_redacted_text", "")
    session.setdefault("m1_redaction_approved", False)
    return state


def create_pseudonymous_account(
    pin: str,
    store: StateStorageBackend,
    current_state: UserState | None = None,
) -> tuple[str, UserState]:
    """Create a pseudonymous USR-XXXX-XXXX account with PBKDF2-hashed 4-digit PIN."""
    if not validate_pin(pin):
        raise ValueError("PIN must be exactly 4 numeric digits (0000-9999).")

    user_id = generate_pseudonymous_user_id()
    pin_salt, pin_hash = hash_pin(pin)
    base_state = current_state.model_copy(deep=True) if current_state else UserState()
    base_state.user_id = user_id
    base_state.is_guest = False

    store.save_account(user_id=user_id, pin_salt=pin_salt, pin_hash=pin_hash, state=base_state)
    return user_id, base_state


def authenticate_account(
    user_id: str,
    pin: str,
    store: StateStorageBackend,
) -> UserState | None:
    """Authenticate an existing pseudonymous user_id + 4-digit PIN."""
    normalized_id = user_id.strip().upper()
    if not USER_ID_PATTERN.fullmatch(normalized_id) or not validate_pin(pin):
        return None

    record = store.get_account(normalized_id)
    if record is None:
        return None

    if not verify_pin(pin, record["pin_salt"], record["pin_hash"]):
        return None

    loaded = UserState.model_validate_json(record["state_json"])
    loaded.user_id = normalized_id
    loaded.is_guest = False
    return loaded


def persist_if_tracked(state: UserState, store: StateStorageBackend | None) -> bool:
    """Persist state only when user opted into pseudonymous tracked mode."""
    if state.is_guest or store is None:
        return False
    return store.update_state(state.user_id, state)


def get_accessible_user_data(state: UserState) -> dict[str, Any]:
    """Return full inspectable JSON dict of stored user data (GDPR Art. 15 Right of Access)."""
    return state.model_dump(mode="json")


def export_user_data_json(state: UserState) -> str:
    """Export machine-readable portable JSON (GDPR Art. 20 Right to Data Portability).

    Guaranteed to exclude PINs, salts, hashes, raw documents, and API keys.
    """
    return json.dumps(get_accessible_user_data(state), indent=2, ensure_ascii=False)


def import_user_data_json(raw_json: str) -> UserState:
    """Restore a user's portable JSON state exported via GDPR Art. 20."""
    return UserState.model_validate_json(raw_json)


def purge_user_data(
    session: MutableMapping[str, Any],
    store: StateStorageBackend | None = None,
) -> UserState:
    """Permanently erase user record & wipe session state (GDPR Art. 17 Right to Erasure)."""
    existing_state = session.get("user_state")
    user_id = (
        existing_state.user_id
        if isinstance(existing_state, UserState)
        else str(session.get("user_id", GUEST_USER_ID))
    )

    if store is not None and user_id and user_id != GUEST_USER_ID:
        store.delete_account(user_id)

    session.clear()
    fresh_state = UserState(user_id=GUEST_USER_ID, is_guest=True)
    session["user_state"] = fresh_state
    session["is_guest"] = True
    session["user_id"] = GUEST_USER_ID
    session["onboarding_completed"] = False
    session["context_confirmed"] = False
    session["pending_new_user_id"] = None
    session["active_nav"] = "Letters"
    session["m1_redaction_report"] = None
    session["m1_edited_redacted_text"] = ""
    session["m1_redaction_approved"] = False
    return fresh_state
