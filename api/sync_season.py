"""
Sync F1 season data from FastF1 to database
Usage: python sync_season.py <year>
Example: python sync_season.py 2024
"""

import psycopg
import os
import sys
import logging
from fastf1_service import fastf1_service

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": os.getenv("DB_PORT", "5432"),
    "dbname": os.getenv("DB_NAME", "raceline_db"),
    "user": os.getenv("DB_USER", "raceline_user"),
    "password": os.getenv("DB_PASSWORD", "raceline_pass"),
}


def sync_season(season: int):
    """Sync complete season data to database"""
    
    logger.info(f"🏁 Starting sync for {season} season...")
    
    # Fetch data from FastF1
    season_data = fastf1_service.sync_season_data(season)
    
    if not season_data['races']:
        logger.error(f"No data found for season {season}")
        return False
    
    # Connect to database
    conn = psycopg.connect(**DB_CONFIG)
    cur = conn.cursor()
    
    try:
        # Remove existing season data to avoid duplicates from prior syncs
        cur.execute("DELETE FROM races WHERE season = %s", (season,))
        
        # Track statistics
        drivers_added = 0
        teams_added = 0
        races_added = 0
        results_added = 0
        
        # Process each race
        for race_info in season_data['races']:
            # Insert or get race
            cur.execute("""
                INSERT INTO races (grand_prix, race_date, circuit, season)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT DO NOTHING
                RETURNING id
            """, (
                race_info['grand_prix'],
                race_info['race_date'],
                race_info['circuit'],
                race_info['season']
            ))
            
            race_result = cur.fetchone()
            if race_result:
                race_id = race_result[0]
                races_added += 1
            else:
                # Race already exists, get its ID
                cur.execute("""
                    SELECT id FROM races 
                    WHERE grand_prix = %s AND season = %s
                """, (race_info['grand_prix'], race_info['season']))
                race_id = cur.fetchone()[0]
            
            # Process results
            if 'results' not in race_info:
                continue
                
            for result in race_info['results']:
                # Insert or get driver
                cur.execute("""
                    INSERT INTO drivers (driver_code, first_name, last_name, nationality, date_of_birth)
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (driver_code) DO UPDATE 
                    SET first_name = EXCLUDED.first_name,
                        last_name = EXCLUDED.last_name
                    RETURNING id
                """, (
                    result['driver_code'],
                    result['driver_first_name'],
                    result['driver_last_name'],
                    'Unknown',  # FastF1 doesn't provide nationality easily
                    None  # DOB not in FastF1 results
                ))
                
                driver_result = cur.fetchone()
                if driver_result:
                    driver_id = driver_result[0]
                    drivers_added += 1
                else:
                    cur.execute("SELECT id FROM drivers WHERE driver_code = %s", 
                              (result['driver_code'],))
                    driver_id = cur.fetchone()[0]
                
                # Insert or get team
                cur.execute("""
                    INSERT INTO teams (team_name)
                    VALUES (%s)
                    ON CONFLICT (team_name) DO NOTHING
                    RETURNING id
                """, (result['team_name'],))
                
                team_result = cur.fetchone()
                if team_result:
                    team_id = team_result[0]
                    teams_added += 1
                else:
                    cur.execute("SELECT id FROM teams WHERE team_name = %s", 
                              (result['team_name'],))
                    team_id = cur.fetchone()[0]
                
                # Insert result (delete existing first to avoid duplicates)
                cur.execute("""
                    DELETE FROM results 
                    WHERE driver_id = %s AND race_id = %s
                """, (driver_id, race_id))
                
                cur.execute("""
                    INSERT INTO results 
                    (driver_id, team_id, race_id, position, points, fastest_lap, status)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (
                    driver_id,
                    team_id,
                    race_id,
                    result['position'],
                    result['points'],
                    result['fastest_lap'],
                    result['status']
                ))
                results_added += 1
        
        conn.commit()
        
        logger.info("=" * 60)
        logger.info(f"✅ Season {season} synced successfully!")
        logger.info(f"📊 Statistics:")
        logger.info(f"   • Drivers added: {drivers_added}")
        logger.info(f"   • Teams added: {teams_added}")
        logger.info(f"   • Races added: {races_added}")
        logger.info(f"   • Results added: {results_added}")
        logger.info("=" * 60)
        
        return True
        
    except Exception as e:
        conn.rollback()
        logger.error(f"❌ Error syncing season: {e}")
        return False
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python sync_season.py <year>")
        print("Example: python sync_season.py 2024")
        sys.exit(1)
    
    try:
        season = int(sys.argv[1])
        if season < 2018 or season > 2025:
            print("Season must be between 2018 and 2025 (FastF1 limitation)")
            sys.exit(1)
        
        success = sync_season(season)
        sys.exit(0 if success else 1)
        
    except ValueError:
        print("Season must be a valid year (e.g., 2024)")
        sys.exit(1)