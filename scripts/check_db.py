import os
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / 'services' / 'api'


def main():
    load_dotenv(ROOT / '.env')
    database_url = os.getenv('DATABASE_URL')
    if not database_url:
        raise SystemExit('DATABASE_URL is missing')
    sys.path.insert(0, str(API_DIR))
    from app.adapters.postgres import PostgresRepository

    repository = PostgresRepository.from_url(database_url)
    try:
        report_count = len(repository.get_all_report_coordinates())
    finally:
        repository.close()
    print(f'Database connection OK. Reports: {report_count}')


if __name__ == '__main__':
    main()