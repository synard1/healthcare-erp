"""
API Key Seed Script
Utility to create API keys for external integrations (RIS/PACS, billing, etc.)
Run: python -m app.domain.integration.seed
"""
import asyncio
import sys
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_async_session
from app.domain.integration.services import api_key_service
from app.domain.tenants.services import hospital_service
from app.domain.users.services import user_service
from app.core.config import settings

async def create_api_key(
    session: AsyncSession,
    name: str,
    hospital_code: str,
    user_email: str,
    permissions: list[str],
    expires_days: int = 90
) -> str:
    """
    Create a new API key for a given hospital and user.

    Returns the plaintext API key (only shown once!).
    """
    # Get hospital
    hospitals = await hospital_service.list_hospitals(session)
    target_hospital = None
    for hosp in hospitals:
        if hosp.code == hospital_code:
            target_hospital = hosp
            break

    if not target_hospital:
        print(f"❌ Hospital with code '{hospital_code}' not found")
        return None

    # Get user
    user = await user_service.get_user_by_email(user_email, session)
    if not user:
        print(f"❌ User with email '{user_email}' not found")
        return None

    # Create API key
    api_key, plaintext = await api_key_service.create_key(
        db=session,
        name=name,
        hospital_id=target_hospital.id,
        permissions=permissions,
        created_by=user.id,
        expires_days=expires_days
    )

    await session.commit()

    print(f"✅ Created API key '{name}' for hospital '{hospital_code}'")
    print(f"   Key ID: {api_key.id}")
    print(f"   Permissions: {permissions}")
    print(f"   Expires: {api_key.expires_at}")
    print(f"\n🔑 PLAINTEXT KEY (store securely!): {plaintext}")
    print(f"\n⚠️  This key will not be shown again!")

    return plaintext


async def list_api_keys(session: AsyncSession, hospital_code: str = None):
    """List all API keys (optionally filtered by hospital)."""
    query = "SELECT id, name, key_prefix, hospital_id, is_active, expires_at, last_used_at, created_at FROM api_keys"
    params = []

    if hospital_code:
        # Join with hospitals to filter by code
        query = """
            SELECT ak.id, ak.name, ak.key_prefix, ak.hospital_id, ak.is_active,
                   ak.expires_at, ak.last_used_at, ak.created_at, h.code
            FROM api_keys ak
            JOIN hospitals h ON ak.hospital_id = h.id
            WHERE h.code = $1
        """
        params = [hospital_code]

    result = await session.execute(query, params)
    rows = result.fetchall()

    print(f"\n📋 API Keys ({len(rows)} found){' for hospital ' + hospital_code if hospital_code else ''}")
    print("-" * 80)
    for row in rows:
        if hospital_code:
            id, name, prefix, hosp_id, is_active, expires, last_used, created, code = row
            print(f"  {name} ({prefix}...) | Hospital: {code} | Active: {is_active}")
        else:
            id, name, prefix, hosp_id, is_active, expires, last_used, created = row
            print(f"  {name} ({prefix}...) | Hospital: {hosp_id} | Active: {is_active}")

    return rows


async def revoke_api_key(session: AsyncSession, key_id: str):
    """Revoke an API key by ID."""
    from uuid import UUID as PyUUID
    try:
        api_key_id = PyUUID(key_id)
    except ValueError:
        print(f"❌ Invalid UUID: {key_id}")
        return False

    success = await api_key_service.revoke_key(session, api_key_id)
    if success:
        await session.commit()
        print(f"✅ Revoked API key {key_id}")
        return True
    else:
        print(f"❌ API key {key_id} not found")
        return False


async def main():
    """CLI interface for API key management."""
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python -m app.domain.integration.seed create <name> <hospital_code> <user_email> <permissions...>")
        print("  python -m app.domain.integration.seed list [hospital_code]")
        print("  python -m app.domain.integration.seed revoke <key_id>")
        print("\nExample:")
        print("  python -m app.domain.integration.seed create 'RIS Integration' 'HOSP001' 'admin@hospital.com' 'sso:read' 'licenses:validate'")
        print("  python -m app.domain.integration.seed list")
        print("  python -m app.domain.integration.seed list HOSP001")
        print("  python -m app.domain.integration.seed revoke abc123...")
        return

    command = sys.argv[1]

    async with get_async_session() as session:
        try:
            if command == "create":
                if len(sys.argv) < 6:
                    print("❌ create requires: name, hospital_code, user_email, and at least 1 permission")
                    return
                name = sys.argv[2]
                hospital_code = sys.argv[3]
                user_email = sys.argv[4]
                permissions = sys.argv[5:]
                await create_api_key(session, name, hospital_code, user_email, permissions)

            elif command == "list":
                hospital_code = sys.argv[2] if len(sys.argv) > 2 else None
                await list_api_keys(session, hospital_code)

            elif command == "revoke":
                if len(sys.argv) < 3:
                    print("❌ revoke requires: <key_id>")
                    return
                key_id = sys.argv[2]
                await revoke_api_key(session, key_id)

            else:
                print(f"❌ Unknown command: {command}")

        except Exception as e:
            print(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
