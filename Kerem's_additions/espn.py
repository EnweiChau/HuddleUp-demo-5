import requests
import json
from datetime import datetime, timezone, timedelta

def parse_date(date_str):
    """
    Robustly parses a date string, handling optional milliseconds and 'Z'.
    Returns a timezone-aware datetime object (UTC).
    """
    if not date_str:
        return None
        
    try:
        # standard ISO format with Z
        if date_str.endswith('Z'):
            # Python < 3.11 fromisoformat doesn't like 'Z', replace with +00:00
            date_str = date_str.replace('Z', '+00:00')
        
        # fromisoformat handles milliseconds automatically in newer python versions
        # and standard ISO formats
        dt = datetime.fromisoformat(date_str)
        return dt
        
    except ValueError:
        # Fallback for older python versions or weird formats
        try:
            # Try format with milliseconds
            return datetime.strptime(date_str, "%Y-%m-%dT%H:%M:%S.%f%z")
        except ValueError:
            pass
            
        try:
            # Try format without milliseconds
            # Manually add UTC timezone if %z fails
            return datetime.strptime(date_str, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
        except ValueError:
            return None

def get_game_info(team_name):
    url = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard"

    try:
        headers = {'User-Agent': 'Mozilla/5.0'}
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        data = response.json()

        season_year = data.get('season', {}).get('year', 'Unknown')
        week_num = data.get('week', {}).get('number', 'Unknown')
        print(f"Checking schedule for: {season_year} Season, Week {week_num}\n")

        events = data.get('events', [])
        found_game = False

        for event in events:
            name = event.get('name', '')
            
            # Case-insensitive check
            if team_name.lower() in name.lower():
                found_game = True
                competitions = event.get('competitions', [])
                if not competitions:
                    continue

                competition = competitions[0]

                # --- FIX: Collect ALL Broadcasts (don't break after first one) ---
                stations = []
                broadcasts = competition.get('broadcasts', [])
                for broadcast in broadcasts:
                    if 'names' in broadcast:
                        stations.extend(broadcast['names'])
                
                # Deduplicate and join
                station_str = ", ".join(list(set(stations))) if stations else "Not Listed"

                # --- FIX: Robust Date Parsing ---
                date_str = competition.get('date', '')
                utc_time = parse_date(date_str)
                
                if utc_time:
                    # Convert to Pacific Time manually to avoid pytz dependency if preferred, 
                    # but using timezone logic here:
                    pst_offset = timedelta(hours=-8) 
                    local_time = utc_time.astimezone(timezone(pst_offset))
                    time_display = local_time.strftime('%A, %b %d at %I:%M %p PT')
                else:
                    time_display = f"Error parsing: {date_str}"

                # Status
                status_desc = event.get('status', {}).get('type', {}).get('detail', 'Unknown')

                print(f"🏈 Matchup:   {name}")
                print(f"📺 TV:        {station_str}")
                print(f"⏰ Time:      {time_display}")
                print(f"📊 Status:    {status_desc}")
                print("-" * 40)
                # We do NOT return here, so we can see if there are duplicates 
                # or if you search "NFL" it lists all.
        
        if not found_game:
            print(f"❌ No game found for '{team_name}'.")

    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    # Try "Packers" (Prime Video exclusive)
    # Try "Rams" (Fox) to verify other channels work
    get_game_info("Packers")