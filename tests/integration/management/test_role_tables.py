import uuid
from typing import Final

import psycopg
import pytest
from integration._support.client import Scenario
from integration._support.database import read_rows, write_rows

ASSIGN: Final = 'INSERT INTO "LiteLLM_RoleAssignment" (user_id, role_id, assigned_by) VALUES (%s, %s, %s)'
HELD: Final = 'SELECT role_id FROM "LiteLLM_RoleAssignment" WHERE user_id = %s'
DELETE_USER: Final = 'DELETE FROM "LiteLLM_UserTable" WHERE user_id = %s'


def test_a_person_holds_a_role_once_and_loses_it_when_deleted(scenario: Scenario) -> None:
    user_id: Final = f"role-holder-{uuid.uuid4().hex}"
    write_rows('INSERT INTO "LiteLLM_UserTable" (user_id) VALUES (%s)', (user_id,))
    scenario.cleanups.callback(write_rows, DELETE_USER, (user_id,))
    write_rows(ASSIGN, (user_id, "some-role", "admin"))
    with pytest.raises(psycopg.errors.UniqueViolation):
        write_rows(ASSIGN, (user_id, "some-role", "admin"))
    assert read_rows(HELD, (user_id,)) == [{"role_id": "some-role"}]

    write_rows(DELETE_USER, (user_id,))
    assert read_rows(HELD, (user_id,)) == []


def test_a_role_is_held_only_by_someone_who_exists() -> None:
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        write_rows(ASSIGN, ("nobody", "some-role", "admin"))


GIVE_KEY: Final = 'INSERT INTO "LiteLLM_KeyRole" (token, role_id, assigned_by) VALUES (%s, %s, %s)'
KEY_HOLDS: Final = 'SELECT role_id FROM "LiteLLM_KeyRole" WHERE token = %s'
DELETE_KEY: Final = 'DELETE FROM "LiteLLM_VerificationToken" WHERE token = %s'
DELETE_ROLE: Final = 'DELETE FROM "LiteLLM_Role" WHERE role_id = %s'


def _stored_key_and_role(scenario: Scenario) -> tuple[str, str]:
    token: Final = f"key-{uuid.uuid4().hex}"
    role_id: Final = f"role-{uuid.uuid4().hex}"
    write_rows(
        'INSERT INTO "LiteLLM_Role" (role_id, name, created_by, updated_by) VALUES (%s, %s, %s, %s)',
        (role_id, role_id, "admin", "admin"),
    )
    scenario.cleanups.callback(write_rows, DELETE_ROLE, (role_id,))
    write_rows('INSERT INTO "LiteLLM_VerificationToken" (token) VALUES (%s)', (token,))
    scenario.cleanups.callback(write_rows, DELETE_KEY, (token,))
    return token, role_id


def test_a_key_keeps_its_role_when_regenerated_and_loses_it_when_deleted(scenario: Scenario) -> None:
    token, role_id = _stored_key_and_role(scenario)
    write_rows(GIVE_KEY, (token, role_id, "admin"))
    with pytest.raises(psycopg.errors.UniqueViolation):
        write_rows(GIVE_KEY, (token, role_id, "admin"))

    regenerated: Final = f"{token}-regenerated"
    write_rows('UPDATE "LiteLLM_VerificationToken" SET token = %s WHERE token = %s', (regenerated, token))
    scenario.cleanups.callback(write_rows, DELETE_KEY, (regenerated,))
    assert read_rows(KEY_HOLDS, (token,)) == []
    assert read_rows(KEY_HOLDS, (regenerated,)) == [{"role_id": role_id}]

    write_rows(DELETE_KEY, (regenerated,))
    assert read_rows(KEY_HOLDS, (regenerated,)) == []


def test_a_role_held_by_a_key_cannot_be_deleted(scenario: Scenario) -> None:
    token, role_id = _stored_key_and_role(scenario)
    write_rows(GIVE_KEY, (token, role_id, "admin"))
    with pytest.raises(psycopg.errors.IntegrityError):
        write_rows(DELETE_ROLE, (role_id,))
    write_rows(DELETE_KEY, (token,))
    write_rows(DELETE_ROLE, (role_id,))


def test_a_key_role_needs_a_stored_key_and_a_stored_role(scenario: Scenario) -> None:
    token, role_id = _stored_key_and_role(scenario)
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        write_rows(GIVE_KEY, ("no-such-key", role_id, "admin"))
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        write_rows(GIVE_KEY, (token, "no-such-role", "admin"))
