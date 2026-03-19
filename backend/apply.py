import asyncio
import asyncpg
import os
import sys


async def run():
    url = "postgresql://postgres.byxkyzmhxyxtuykrvare:hGLFI3ktC0tBUqop@aws-1-ap-northeast-2.pooler.supabase.com:6543/postgres"
    conn = await asyncpg.connect(url)

    files = [
        "20260309000003_add_webhooks.sql",
        "20260314000002_add_invoices_payments_webhooks.sql",
        "20260316000001_add_webhook_configs.sql",
        "20260316000002_add_webhook_signature.sql",
        "20260318000001_add_api_keys.sql",
        "20260318000002_add_licenses.sql",
        "20260318000003_add_hospital_id_activity_logs.sql",
    ]

    out = open("/app/apply_output.txt", "w")

    for filename in files:
        filepath = os.path.join("/app", filename)
        if os.path.exists(filepath):
            with open(filepath, "r", encoding="utf-8") as f:
                sql = f.read()
            out.write(f"Applying {filename}...\n")
            try:
                await conn.execute("BEGIN")
                await conn.execute(sql)
                await conn.execute("COMMIT")
                version = filename.split("_")[0]
                try:
                    await conn.execute(
                        "INSERT INTO supabase_migrations.schema_migrations (version) VALUES ($1) ON CONFLICT DO NOTHING",
                        version,
                    )
                except Exception as e:
                    pass
                out.write(f"Success: {filename}\n")
            except Exception as e:
                await conn.execute("ROLLBACK")
                out.write(f"Error applying {filename}: {e}\n")
        else:
            out.write(f"File not found: {filename}\n")

    await conn.close()
    out.close()


asyncio.run(run())
