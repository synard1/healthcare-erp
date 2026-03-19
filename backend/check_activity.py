import asyncio
from app.core.supabase_client import supabase_client


async def check():
    # Get table info
    r = await supabase_client.client.get(
        f"{supabase_client.supabase_url}/rest/v1/activity_logs",
        params={"select": "*", "limit": 1},
        headers=supabase_client.headers,
    )
    print(f"Activity logs columns: {r.status_code}")
    print(f"Response: {r.text[:500]}")


asyncio.run(check())
