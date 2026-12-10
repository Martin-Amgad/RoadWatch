from dotenv import load_dotenv
import os, psycopg
load_dotenv(".env")
c = psycopg.connect(os.environ["DATABASE_URL"])
row = c.execute(
    "SELECT id, cluster_id, (cluster_id IS NULL) AS is_null FROM reports WHERE id = %s",
    ("eedc2e89-a538-4dd7-a88d-d31f723ce112",),
).fetchone()
print("row:", row)
c.close()
