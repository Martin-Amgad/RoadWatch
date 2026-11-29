import argparse
import io
import os
import random
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
RANDOM_SEED = 2403
MAX_ROW_COUNT = 100
GROUP_COUNT = 4
GROUP_SPACING_LAT_DEG = 0.006
GROUP_SPACING_LON_DEG = 0.008
JITTER_DEG = 0.0002
DEMO_CONFIDENCE = 0.8
DEMO_BBOX = [100.0, 100.0, 450.0, 400.0]
PLACEHOLDER_IMAGE_SIZE = (900, 550)

# (damage_category, severity_label, severity_score)
DAMAGE_PROFILES = (
    ('pothole', 'High', 0.80),
    ('alligator_crack', 'Medium', 0.55),
    ('transverse_crack', 'Low', 0.30),
    ('longitudinal_crack', 'Low', 0.20),
    (None, 'None', 0.0),
)
STATUSES = ('Submitted', 'Under Review', 'Resolved')

INSERT_REPORT_SQL = '''
    INSERT INTO public.reports (
        id, image_path, location, description, damage_category, confidence,
        detections, severity_label, severity_score, status
    ) VALUES (
        %s, %s,
        extensions.ST_SetSRID(extensions.ST_MakePoint(%s, %s), 4326)::extensions.geography,
        %s, %s, %s, %s, %s, %s, %s
    )
    ON CONFLICT (id) DO NOTHING
'''


def make_demo_rows(base_lat=30.0444, base_lon=31.2357, count=20):
    randomizer = random.Random(RANDOM_SEED)
    rows = []
    for index in range(count):
        group = index % GROUP_COUNT
        category, label, score = DAMAGE_PROFILES[index % len(DAMAGE_PROFILES)]
        has_detection = category is not None
        report_id = uuid5(NAMESPACE_URL, f'roadwatch-demo-report-{index:02d}')
        rows.append({
            'id': report_id,
            'image_path': f'reports/demo/{report_id}.png',
            'latitude': base_lat + (group - 1) * GROUP_SPACING_LAT_DEG
            + randomizer.uniform(-JITTER_DEG, JITTER_DEG),
            'longitude': base_lon + (group - 1) * GROUP_SPACING_LON_DEG
            + randomizer.uniform(-JITTER_DEG, JITTER_DEG),
            'description': f'SYNTHETIC DEMO REPORT {index + 1:02d}; not an actual road damage event.',
            'damage_category': category,
            'confidence': DEMO_CONFIDENCE if has_detection else 0.0,
            'detections': [{
                'class_name': category,
                'confidence': DEMO_CONFIDENCE,
                'bbox': DEMO_BBOX,
            }] if has_detection else [],
            'severity_label': label,
            'severity_score': score,
            'status': STATUSES[index % len(STATUSES)],
        })
    return rows


def placeholder_png(index):
    from PIL import Image, ImageDraw

    img = Image.new('RGB', PLACEHOLDER_IMAGE_SIZE, (233, 237, 241))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((25, 25, 875, 525), radius=25, outline=(55, 75, 100), width=5)
    draw.text((80, 180), 'ROADWATCH  |  DEMO ONLY', fill=(27, 54, 88))
    draw.text((80, 240), f'Synthetic report #{index:02d}', fill=(27, 54, 88))
    draw.text((80, 305), 'Placeholder image - NOT a real road photograph', fill=(80, 80, 80))
    output = io.BytesIO()
    img.save(output, format='PNG')
    return output.getvalue()


def upload_demo_images(rows, url, service_key, bucket):
    from supabase import create_client

    if not url or not service_key:
        raise SystemExit('SUPABASE_URL and SUPABASE_SERVICE_KEY required for --upload-images')
    store = create_client(url, service_key).storage.from_(bucket)
    for index, row in enumerate(rows, start=1):
        store.upload(
            path=row['image_path'],
            file=placeholder_png(index),
            file_options={'content-type': 'image/png', 'upsert': 'true'},
        )
    print(f'Uploaded {len(rows)} clearly labeled placeholder images to {bucket}')


def insert_rows(database_url, rows):
    import psycopg
    from psycopg.types.json import Jsonb

    inserted = 0
    with psycopg.connect(database_url, connect_timeout=10) as connection:
        for row in rows:
            cursor = connection.execute(INSERT_REPORT_SQL, (
                row['id'], row['image_path'], row['longitude'], row['latitude'],
                row['description'], row['damage_category'], row['confidence'],
                Jsonb(row['detections']), row['severity_label'],
                row['severity_score'], row['status'],
            ))
            inserted += cursor.rowcount
    return inserted


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--upload-images', action='store_true')
    parser.add_argument('--count', type=int, default=20)
    args = parser.parse_args()
    if not 1 <= args.count <= MAX_ROW_COUNT:
        parser.error(f'count must be between 1 and {MAX_ROW_COUNT}')
    load_dotenv(ROOT / '.env')
    database_url = os.getenv('DATABASE_URL')
    if not database_url:
        raise SystemExit('DATABASE_URL is missing')
    rows = make_demo_rows(
        float(os.getenv('DEMO_BASE_LAT', '30.0444')),
        float(os.getenv('DEMO_BASE_LON', '31.2357')),
        args.count,
    )
    if args.upload_images:
        upload_demo_images(
            rows,
            os.getenv('SUPABASE_URL'),
            os.getenv('SUPABASE_SERVICE_KEY'),
            os.getenv('SUPABASE_BUCKET', 'road-images'),
        )
    inserted = insert_rows(database_url, rows)
    print(f'Seed finished: {inserted} new reports, {len(rows) - inserted} previously present')
    if not args.upload_images:
        print('Image paths are synthetic. Run with --upload-images for actual placeholder objects.')


if __name__ == '__main__':
    main()