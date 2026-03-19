import asyncio
from app.core.supabase_client import supabase_client, RestApiClient

async def test():
    rest = RestApiClient(supabase_client)
    res = rest.table('product_modules').select('*').eq('product_id', 'e2a1b3c4-d5e6-4f7a-8b9c-0d1e2f3a4b5c').execute()
    print("product_modules records for e2a1b3c4-d5e6-4f7a-8b9c-0d1e2f3a4b5c:")
    print(res.data)
    
    if res.data:
        mids = [r['module_id'] for r in res.data]
        print("Module IDs:", mids)
        mres = rest.table('modules').select('*, sub_modules(*, features(*))').in_('id', mids).execute()
        print("Modules count:", len(mres.data))
        print("First module data summary:", {k: v for k, v in mres.data[0].items() if k != 'sub_modules'} if mres.data else "None")

if __name__ == "__main__":
    asyncio.run(test())
