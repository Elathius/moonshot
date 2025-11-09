"""
Calendar Agent (calendar_agent.py)
Handles all Google Calendar operations: create events, check availability, reschedule
"""
import os
import json
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
import dateparser

from google.oauth2.credentials import Credentials
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

import config


class CalendarAgent:
    def __init__(self):
        self.service = self._initialize_service()
        # Use the specific calendar ID from config
        self.calendar_id = getattr(config, "GOOGLE_CALENDAR_ID", "primary")
        if self.calendar_id != "primary":
            print(f"[CALENDAR] Using calendar: {self.calendar_id[:20]}...")
    
    def _initialize_service(self):
        """Initialize Google Calendar API service"""
        creds_file = getattr(config, "GOOGLE_SERVICE_ACCOUNT_FILE", "service_account.json")
        
        if not os.path.exists(creds_file):
            print(f"[CALENDAR] Warning: {creds_file} not found. Create service account credentials.")
            print("[CALENDAR] Visit: https://console.cloud.google.com/apis/credentials")
            return None
        
        try:
            creds = service_account.Credentials.from_service_account_file(
                creds_file,
                scopes=['https://www.googleapis.com/auth/calendar']
            )
            
            service = build('calendar', 'v3', credentials=creds)
            print("[CALENDAR] Successfully initialized Google Calendar API")
            return service
            
        except Exception as e:
            print(f"[CALENDAR] Failed to initialize: {e}")
            return None
    
    def parse_datetime(self, dt_string: str) -> Optional[datetime]:
        """Parse flexible datetime strings like 'tomorrow 3pm', 'friday 4:30pm', 'next monday 2pm'"""
        try:
            # Use dateparser for flexible parsing
            parsed = dateparser.parse(
                dt_string,
                settings={
                    'PREFER_DATES_FROM': 'future',
                    'RELATIVE_BASE': datetime.now()
                }
            )
            return parsed
        except Exception as e:
            print(f"[CALENDAR] Failed to parse datetime '{dt_string}': {e}")
            return None
    
    def get_upcoming_events(self, days: int = 7) -> List[Dict[str, Any]]:
        """Get upcoming events for context"""
        if not self.service:
            return []
        
        try:
            now = datetime.utcnow().isoformat() + 'Z'
            future = (datetime.utcnow() + timedelta(days=days)).isoformat() + 'Z'
            
            events_result = self.service.events().list(
                calendarId=self.calendar_id,
                timeMin=now,
                timeMax=future,
                maxResults=20,
                singleEvents=True,
                orderBy='startTime'
            ).execute()
            
            events = events_result.get('items', [])
            
            formatted = []
            for event in events:
                formatted.append({
                    'id': event['id'],
                    'summary': event.get('summary', 'Untitled'),
                    'start': event['start'].get('dateTime', event['start'].get('date')),
                    'end': event['end'].get('dateTime', event['end'].get('date')),
                    'attendees': [a.get('email') for a in event.get('attendees', [])]
                })
            
            return formatted
            
        except HttpError as e:
            print(f"[CALENDAR] Error fetching events: {e}")
            return []
    
    def create_event(self, 
                    title: str,
                    start_datetime: datetime,
                    duration_minutes: int = 60,
                    attendees: List[str] = None,
                    description: str = "",
                    location: str = "") -> Dict[str, Any]:
        """Create a calendar event"""
        if not self.service:
            return {
                "success": False,
                "message": "Calendar service not initialized",
                "details": {}
            }
        
        end_datetime = start_datetime + timedelta(minutes=duration_minutes)
        
        event_body = {
            'summary': title,
            'description': description,
            'start': {
                'dateTime': start_datetime.isoformat(),
                'timeZone': getattr(config, "TIMEZONE", "America/Chicago"),
            },
            'end': {
                'dateTime': end_datetime.isoformat(),
                'timeZone': getattr(config, "TIMEZONE", "America/Chicago"),
            },
            'reminders': {
                'useDefault': False,
                'overrides': [
                    {'method': 'popup', 'minutes': 10},
                ],
            },
        }
        
        if location:
            event_body['location'] = location
        
        # Note: Service accounts cannot invite attendees without Domain-Wide Delegation
        # We skip attendees to avoid permission errors
        # if attendees:
        #     event_body['attendees'] = [{'email': email} for email in attendees]
        
        try:
            event = self.service.events().insert(
                calendarId=self.calendar_id,
                body=event_body,
                sendUpdates='none'  # Don't send notifications (service account limitation)
            ).execute()
            
            return {
                "success": True,
                "message": f"Event '{title}' created successfully",
                "details": {
                    "event_id": event['id'],
                    "event_link": event.get('htmlLink'),
                    "start": start_datetime.isoformat(),
                    "end": end_datetime.isoformat(),
                    "title": title,
                    "attendees": attendees or []
                }
            }
            
        except HttpError as e:
            return {
                "success": False,
                "message": f"Failed to create event: {str(e)}",
                "details": {}
            }
    
    def check_availability(self, 
                          start_datetime: datetime,
                          duration_minutes: int,
                          attendees: List[str] = None) -> Dict[str, Any]:
        """Check if time slot is available for given attendees"""
        if not self.service:
            return {"available": False, "conflicts": [], "message": "Service not initialized"}
        
        end_datetime = start_datetime + timedelta(minutes=duration_minutes)
        
        body = {
            "timeMin": start_datetime.isoformat() + 'Z',
            "timeMax": end_datetime.isoformat() + 'Z',
            "items": [{"id": self.calendar_id}]
        }
        
        if attendees:
            body["items"].extend([{"id": email} for email in attendees])
        
        try:
            result = self.service.freebusy().query(body=body).execute()
            calendars = result.get('calendars', {})
            
            conflicts = []
            for cal_id, cal_data in calendars.items():
                busy_times = cal_data.get('busy', [])
                if busy_times:
                    conflicts.append({
                        "calendar": cal_id,
                        "busy_times": busy_times
                    })
            
            return {
                "available": len(conflicts) == 0,
                "conflicts": conflicts,
                "message": "Available" if len(conflicts) == 0 else f"Conflicts found for {len(conflicts)} calendars"
            }
            
        except HttpError as e:
            return {
                "available": False,
                "conflicts": [],
                "message": f"Error checking availability: {str(e)}"
            }
    
    def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Main execution method called by main agent.
        Expected params format:
        {
            "title": "Meeting Title",
            "datetime": "friday 3pm" or "2025-11-15 15:00",
            "duration_minutes": 45,
            "attendees": ["email1@example.com", "email2@example.com"],
            "description": "Optional description",
            "location": "Optional location"
        }
        """
        # Extract and validate parameters
        title = params.get("title", "Untitled Meeting")
        dt_string = params.get("datetime")
        duration = params.get("duration_minutes", 60)
        attendees_raw = params.get("attendees", [])
        description = params.get("description", "")
        location = params.get("location", "")
        
        # Filter attendees to only include valid email addresses
        attendees = []
        if attendees_raw and isinstance(attendees_raw, list):
            for att in attendees_raw:
                if isinstance(att, str) and "@" in att and "." in att:
                    attendees.append(att)
        
        if not dt_string:
            return {
                "success": False,
                "agent": "CALENDAR",
                "message": "No datetime provided",
                "details": {}
            }
        
        # Parse datetime
        start_dt = self.parse_datetime(dt_string)
        if not start_dt:
            return {
                "success": False,
                "agent": "CALENDAR",
                "message": f"Could not parse datetime: {dt_string}",
                "details": {}
            }
        
        print(f"[CALENDAR] Creating event: '{title}' at {start_dt.isoformat()}")
        
        # Check availability first
        availability = self.check_availability(start_dt, duration, attendees)
        
        if not availability["available"]:
            print(f"[CALENDAR] Warning: Time slot has conflicts")
            # Still create the event but note the conflict
        
        # Create the event
        result = self.create_event(
            title=title,
            start_datetime=start_dt,
            duration_minutes=duration,
            attendees=attendees,
            description=description,
            location=location
        )
        
        result["agent"] = "CALENDAR"
        result["availability_check"] = availability
        
        return result


# Testing
if __name__ == "__main__":
    agent = CalendarAgent()
    
    # Test: Create event tomorrow at 3pm
    test_params = {
        "title": "Test Meeting - Dashboard Review",
        "datetime": "tomorrow 3pm",
        "duration_minutes": 45,
        "attendees": [],
        "description": "Testing calendar agent",
        "location": "Google Meet"
    }
    
    result = agent.execute(test_params)
    print(json.dumps(result, indent=2))
