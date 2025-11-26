"""
FastF1 Data Service - Fetch real F1 data using FastF1 library
"""

import fastf1
import logging
from typing import List, Dict, Optional
import pandas as pd
from datetime import datetime
import os

logger = logging.getLogger(__name__)

# Enable FastF1 cache to speed up repeated requests
cache_dir = '/tmp/fastf1_cache'
os.makedirs(cache_dir, exist_ok=True)
fastf1.Cache.enable_cache(cache_dir)

class FastF1Service:
    """Service to fetch F1 data using FastF1 library"""
    
    RACE_POINTS = [25, 18, 15, 12, 10, 8, 6, 4, 2, 1]
    FASTEST_LAP_POINTS = 1
    
    def __init__(self):
        self.current_year = datetime.now().year
    
    def get_available_seasons(self, start_year: int = 2020) -> List[int]:
        """Get list of available seasons"""
        try:
            # FastF1 supports 2018 onwards with full data
            current_year = datetime.now().year
            return list(range(current_year, start_year - 1, -1))
        except Exception as e:
            logger.error(f"Error getting seasons: {e}")
            return []
    
    def get_season_schedule(self, season: int) -> List[Dict]:
        """Get race schedule for a season"""
        try:
            schedule = fastf1.get_event_schedule(season)
            races = []
            
            for idx, event in schedule.iterrows():
                # Only include races (not testing)
                if event['EventFormat'] not in ['conventional', 'sprint', 'sprint_shootout', 'sprint_qualifying']:
                    continue
                    
                race_info = {
                    'round': int(event['RoundNumber']),
                    'grand_prix': event['EventName'],
                    'country': event['Country'],
                    'location': event['Location'],
                    'circuit': event.get('OfficialEventName', event['EventName']),
                    'race_date': event['EventDate'].strftime('%Y-%m-%d') if pd.notna(event['EventDate']) else None,
                    'season': season
                }
                races.append(race_info)
            
            return races
        except Exception as e:
            logger.error(f"Error fetching schedule for {season}: {e}")
            return []
    
    def get_race_results(self, season: int, round_number: int) -> Optional[Dict]:
        """Get results for a specific race"""
        try:
            # Load the race session
            race = fastf1.get_session(season, round_number, 'R')
            race.load(telemetry=False, weather=False)
            
            
            # Get race results
            results_df = race.results
            
            if results_df.empty:
                logger.warning(f"No results for {season} round {round_number}")
                return None
            
            results_df = results_df.copy()
            if 'Points' not in results_df.columns:
                results_df['Points'] = 0.0
            
            needs_fallback = self._needs_classification_fallback(results_df)
            if needs_fallback:
                logger.warning(
                    "Official classification missing for %s round %s. "
                    "Deriving results from timing data.",
                    season,
                    round_number
                )
                results_df = self._derive_results_from_timing(race, results_df)
            
            fastest_lap_driver = self._determine_fastest_lap_driver(race, results_df)
            if fastest_lap_driver:
                results_df['fastest_lap_awarded'] = (
                    results_df['DriverNumber'].astype(str) == fastest_lap_driver
                )
                if needs_fallback:
                    results_df.loc[
                        results_df['fastest_lap_awarded'], 'Points'
                    ] = results_df.loc[
                        results_df['fastest_lap_awarded'], 'Points'
                    ].fillna(0.0) + self.FASTEST_LAP_POINTS
            else:
                results_df['fastest_lap_awarded'] = False
            
            results_df = results_df.sort_values('Position', kind='mergesort')
            results = []
            
            for idx, row in results_df.iterrows():
                # Handle missing data
                position = int(row['Position']) if pd.notna(row['Position']) else 99
                points = float(row['Points']) if pd.notna(row['Points']) else 0.0
                
                # Check for fastest lap bonus point
                fastest_lap = bool(row.get('fastest_lap_awarded', False))
                
                result = {
                    'position': position,
                    'driver_code': str(row['Abbreviation']) if pd.notna(row['Abbreviation']) else 'UNK',
                    'driver_first_name': str(row['FirstName']) if pd.notna(row['FirstName']) else 'Unknown',
                    'driver_last_name': str(row['LastName']) if pd.notna(row['LastName']) else 'Driver',
                    'driver_number': int(row['DriverNumber']) if pd.notna(row['DriverNumber']) else 0,
                    'team_name': str(row['TeamName']) if pd.notna(row['TeamName']) else 'Unknown Team',
                    'points': points,
                    'fastest_lap': fastest_lap,
                    'status': str(row['Status']) if pd.notna(row['Status']) else 'Unknown',
                    'grid_position': int(row['GridPosition']) if pd.notna(row['GridPosition']) else position,
                }
                results.append(result)
            
            return {
                'season': season,
                'round': round_number,
                'grand_prix': race.event['EventName'],
                'race_date': race.event['EventDate'].strftime('%Y-%m-%d'),
                'circuit': race.event['Location'],
                'results': results
            }
            
        except Exception as e:
            logger.error(f"Error fetching results for {season} round {round_number}: {e}")
            return None
    
    def get_driver_standings(self, season: int) -> List[Dict]:
        """Calculate driver championship standings from race results"""
        try:
            schedule = fastf1.get_event_schedule(season)
            driver_points = {}
            driver_wins = {}
            driver_info = {}
            
            # Get completed races only
            completed_races = schedule[schedule['EventDate'] <= pd.Timestamp.now()]
            
            for idx, event in completed_races.iterrows():
                try:
                    round_num = int(event['RoundNumber'])
                    race_data = self.get_race_results(season, round_num)
                    
                    if not race_data:
                        continue
                    
                    for result in race_data['results']:
                        code = result['driver_code']
                        
                        # Initialize driver if not seen before
                        if code not in driver_points:
                            driver_points[code] = 0
                            driver_wins[code] = 0
                            driver_info[code] = {
                                'first_name': result['driver_first_name'],
                                'last_name': result['driver_last_name'],
                                'team': result['team_name']
                            }
                        
                        # Add points
                        driver_points[code] += result['points']
                        
                        # Count wins
                        if result['position'] == 1:
                            driver_wins[code] += 1
                        
                        # Update team (in case of mid-season transfers)
                        driver_info[code]['team'] = result['team_name']
                
                except Exception as e:
                    logger.warning(f"Skipping round {event.get('RoundNumber')}: {e}")
                    continue
            
            # Build standings list
            standings = []
            for code, points in sorted(driver_points.items(), key=lambda x: (-x[1], -driver_wins[x[0]])):
                standings.append({
                    'driver_code': code,
                    'driver_first_name': driver_info[code]['first_name'],
                    'driver_last_name': driver_info[code]['last_name'],
                    'team_name': driver_info[code]['team'],
                    'points': points,
                    'wins': driver_wins[code]
                })
            
            # Add positions
            for idx, standing in enumerate(standings, 1):
                standing['position'] = idx
            
            return standings
            
        except Exception as e:
            logger.error(f"Error calculating driver standings: {e}")
            return []
    
    def get_constructor_standings(self, season: int) -> List[Dict]:
        """Calculate constructor championship standings"""
        try:
            driver_standings = self.get_driver_standings(season)
            
            team_points = {}
            team_wins = {}
            
            for driver in driver_standings:
                team = driver['team_name']
                if team not in team_points:
                    team_points[team] = 0
                    team_wins[team] = 0
                
                team_points[team] += driver['points']
                team_wins[team] += driver['wins']
            
            standings = []
            for team, points in sorted(team_points.items(), key=lambda x: (-x[1], -team_wins[x[0]])):
                standings.append({
                    'team_name': team,
                    'points': points,
                    'wins': team_wins[team]
                })
            
            # Add positions
            for idx, standing in enumerate(standings, 1):
                standing['position'] = idx
            
            return standings
            
        except Exception as e:
            logger.error(f"Error calculating constructor standings: {e}")
            return []
    
    def sync_season_data(self, season: int) -> Dict:
        """Sync all data for a complete season"""
        logger.info(f"🏁 Starting FastF1 sync for season {season}")
        
        try:
            schedule = self.get_season_schedule(season)
            total_races = len(schedule)
            synced_races = []
            total_results = 0
            
            # Get completed races
            for race_info in schedule:
                try:
                    race_data = self.get_race_results(season, race_info['round'])
                    
                    if race_data and race_data['results']:
                        race_info['results'] = race_data['results']
                        synced_races.append(race_info)
                        total_results += len(race_data['results'])
                        logger.info(f"✓ Synced {race_info['grand_prix']}")
                    else:
                        logger.info(f"⊘ Skipped {race_info['grand_prix']} (not completed yet)")
                        
                except Exception as e:
                    logger.warning(f"Failed to sync {race_info['grand_prix']}: {e}")
                    continue
            
            # Get standings
            driver_standings = self.get_driver_standings(season)
            constructor_standings = self.get_constructor_standings(season)
            
            logger.info(
                f"✅ Synced {len(synced_races)}/{total_races} races, "
                f"{total_results} results for season {season}"
            )
            
            return {
                'season': season,
                'races': synced_races,
                'driver_standings': driver_standings,
                'constructor_standings': constructor_standings,
                'synced_races': len(synced_races),
                'total_scheduled_races': total_races
            }
            
        except Exception as e:
            logger.error(f"Error syncing season {season}: {e}")
            return {
                'season': season,
                'races': [],
                'driver_standings': [],
                'constructor_standings': [],
                'synced_races': 0,
                'total_scheduled_races': 0,
                'error': str(e)
            }


    def _needs_classification_fallback(self, results_df: pd.DataFrame) -> bool:
        """Determine if we need to derive results from timing data."""
        if 'Position' not in results_df.columns or results_df['Position'].isna().all():
            return True
        if 'Points' not in results_df.columns or results_df['Points'].isna().all():
            return True
        return False

    def _derive_results_from_timing(
        self,
        race,
        driver_info: pd.DataFrame
    ) -> pd.DataFrame:
        """Re-create a classification table using lap timing data."""
        laps = race.laps
        if laps.empty:
            raise ValueError("Timing data unavailable for fallback classification")
        
        total_laps = int(race.total_laps) if race.total_laps else int(laps['LapNumber'].max())
        total_laps = max(total_laps, 1)
        
        lap_group = (
            laps.sort_values('LapNumber')
            .groupby('DriverNumber')
            .agg({
                'Position': 'last',
                'LapNumber': 'last',
                'Time': 'last'
            })
            .rename(columns={
                'Position': 'timing_position',
                'LapNumber': 'completed_laps',
                'Time': 'finish_time'
            })
        )
        
        driver_df = driver_info.copy()
        driver_df = driver_df.join(lap_group, how='left')
        driver_df['completed_laps'] = driver_df['completed_laps'].fillna(0)
        driver_df['finish_time'] = driver_df['finish_time'].fillna(pd.Timedelta(0))
        driver_df['timing_position'] = driver_df['timing_position'].fillna(len(driver_df) + 1)
        
        finishers = driver_df[driver_df['completed_laps'] >= total_laps].sort_values('finish_time')
        non_finishers = driver_df[driver_df['completed_laps'] < total_laps].sort_values(
            ['completed_laps', 'finish_time'],
            ascending=[False, True]
        )
        
        ordered = pd.concat([finishers, non_finishers])
        ordered['Position'] = range(1, len(ordered) + 1)
        ordered['Position'] = ordered['Position'].astype(int)
        ordered['Status'] = ordered['completed_laps'].apply(
            lambda laps_done: self._status_from_laps(laps_done, total_laps)
        )
        ordered['Points'] = ordered['Position'].apply(self._race_points_for_position).astype(float)
        return ordered

    def _race_points_for_position(self, position: int) -> float:
        if position <= 0 or position > len(self.RACE_POINTS):
            return 0.0
        return float(self.RACE_POINTS[position - 1])

    @staticmethod
    def _status_from_laps(completed_laps: float, total_laps: int) -> str:
        if pd.isna(completed_laps):
            return 'DNF'
        if completed_laps >= total_laps:
            return 'Finished'
        laps_down = int(total_laps - completed_laps)
        return f"DNF (+{laps_down} laps)" if laps_down > 0 else 'DNF'

    def _determine_fastest_lap_driver(self, race, results_df: pd.DataFrame) -> Optional[str]:
        """Find the driver who set the fastest lap (restricted to classified top 10)."""
        laps = getattr(race, 'laps', pd.DataFrame())
        if laps.empty or 'LapTime' not in laps.columns:
            return None
        if 'DriverNumber' not in results_df.columns:
            return None
        
        lap_times = laps[['DriverNumber', 'LapTime']].dropna()
        if lap_times.empty:
            return None
        
        lap_times = lap_times[lap_times['LapTime'] > pd.Timedelta(0)]
        if lap_times.empty:
            return None
        
        driver_order = results_df['DriverNumber'].astype(str).tolist()
        top10 = set(driver_order[:10])
        if not top10:
            return None
        
        lap_times = lap_times[lap_times['DriverNumber'].isin(top10)]
        if lap_times.empty:
            return None
        
        fastest_row = lap_times.loc[lap_times['LapTime'].idxmin()]
        return str(fastest_row['DriverNumber'])


# Singleton instance
fastf1_service = FastF1Service()