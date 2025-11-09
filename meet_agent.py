"""
Meet Agent (meet_agent.py)
Handles Google Meet link creation and management
"""
import os
import json
from typing import Dict, Any
from datetime import datetime, timedelta

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

import config


class MeetAgent:
    def __init__(self):
        self.calendar_id = getattr(config, "Google_calendar_email", "primary")
        self.service = self._initialize_service()
    
    def _initialize_service(self):
        """Initialize Google Calendar API service (Meet links are created via Calendar API)"""
        creds_file = getattr(config, "GOOGLE_SERVICE_ACCOUNT_FILE", "service_account.json")
        
        if not os.path.exists(creds_file):
            print(f"[MEET] Warning: {creds_file} not found. Create service account credentials.")
            return None
        
        try:
            creds = service_account.Credentials.from_service_account_file(
                creds_file,
                scopes=[
                    'https://www.googleapis.com/auth/calendar',
                    'https://www.googleapis.com/auth/calendar.events'
                ]
            )
            
            service = build('calendar', 'v3', credentials=creds)
            print("[MEET] Successfully initialized Google Calendar API for Meet links")
            return service
            
        except Exception as e:
            print(f"[MEET] Failed to initialize: {e}")
            return None
    
    def create_meet_link(self, 
                        title: str = "Quick Meeting",
                        start_datetime: datetime = None,
                        duration_minutes: int = 60,
                        attendees: list = None) -> Dict[str, Any]:
        """
        Create a Google Meet link by creating a calendar event with conferencing enabled.
        Returns the Meet link and event details.
        """
        if not self.service:
            return {
                "success": False,
                "message": "Service not initialized",
                "details": {}
            }
        
        # Default to now if no start time provided
        if not start_datetime:
            start_datetime = datetime.now() + timedelta(minutes=5)
        
        end_datetime = start_datetime + timedelta(minutes=duration_minutes)
        
        event_body = {
            'summary': title,
            'start': {
                'dateTime': start_datetime.isoformat(),
                'timeZone': getattr(config, "TIMEZONE", "America/Chicago"),
            },
            'end': {
                'dateTime': end_datetime.isoformat(),
                'timeZone': getattr(config, "TIMEZONE", "America/Chicago"),
            },
            'conferenceData': {
                'createRequest': {
                    'requestId': f"meet-{int(datetime.now().timestamp())}",
                    'conferenceSolutionKey': {'type': 'hangoutsMeet'}
                }
            },
            'reminders': {
                'useDefault': False,
                'overrides': [
                    {'method': 'popup', 'minutes': 10},
                ],
            },
        }
        
        if attendees:
            event_body['attendees'] = [{'email': email} for email in attendees]
        
        try:
            event = self.service.events().insert(
                calendarId=self.calendar_id,
                body=event_body,
                conferenceDataVersion=1,  # Required for Meet link creation
                sendUpdates='all'
            ).execute()
            
            # Extract Meet link
            meet_link = None
            conference_data = event.get('conferenceData', {})
            entry_points = conference_data.get('entryPoints', [])
            
            for entry in entry_points:
                if entry.get('entryPointType') == 'video':
                    meet_link = entry.get('uri')
                    break
            
            if not meet_link:
                meet_link = event.get('hangoutLink', 'No Meet link generated')
            
            return {
                "success": True,
                "agent": "MEET",
                "message": f"Google Meet link created for '{title}'",
                "details": {
                    "meet_link": meet_link,
                    "event_id": event['id'],
                    "event_link": event.get('htmlLink'),
                    "title": title,
                    "start": start_datetime.isoformat(),
                    "end": end_datetime.isoformat(),
                    "attendees": attendees or []
                }
            }
            
        except HttpError as e:
            return {
                "success": False,
                "agent": "MEET",
                "message": f"Failed to create Meet link: {str(e)}",
                "details": {}
            }
    
    def add_meet_to_existing_event(self, event_id: str) -> Dict[str, Any]:
        """Add Google Meet link to an existing calendar event"""
        if not self.service:
            return {"success": False, "message": "Service not initialized"}
        
        try:
            # Get existing event
            event = self.service.events().get(
                calendarId=self.calendar_id,
                eventId=event_id
            ).execute()
            
            # Add conference data
            event['conferenceData'] = {
                'createRequest': {
                    'requestId': f"meet-{int(datetime.now().timestamp())}",
                    'conferenceSolutionKey': {'type': 'hangoutsMeet'}
                }
            }
            
            # Update event
            updated_event = self.service.events().update(
                calendarId=self.calendar_id,
                eventId=event_id,
                body=event,
                conferenceDataVersion=1,
                sendUpdates='all'
            ).execute()
            
            # Extract Meet link
            meet_link = None
            conference_data = updated_event.get('conferenceData', {})
            entry_points = conference_data.get('entryPoints', [])
            
            for entry in entry_points:
                if entry.get('entryPointType') == 'video':
                    meet_link = entry.get('uri')
                    break
            
            if not meet_link:
                meet_link = updated_event.get('hangoutLink')
            
            return {
                "success": True,
                "agent": "MEET",
                "message": f"Google Meet added to event",
                "details": {
                    "meet_link": meet_link,
                    "event_id": event_id,
                    "event_link": updated_event.get('htmlLink')
                }
            }
            
        except HttpError as e:
            return {
                "success": False,
                "agent": "MEET",
                "message": f"Failed to add Meet to event: {str(e)}",
                "details": {}
            }
    
    def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Main execution method called by main agent.
        Expected params format:
        {
            "title": "Meeting Title",
            "datetime": datetime object or None,
            "duration_minutes": 60,
            "attendees": ["email1@example.com"],
            "event_id": "existing_event_id" (optional, to add Meet to existing event)
        }
        """
        event_id = params.get("event_id")
        
        # If event_id provided, add Meet to existing event
        if event_id:
            return self.add_meet_to_existing_event(event_id)
        
        # Otherwise create new event with Meet link
        title = params.get("title", "Quick Meeting")
        start_dt = params.get("datetime")  # Should be datetime object or None
        duration = params.get("duration_minutes", 60)
        attendees = params.get("attendees", [])
        
        return self.create_meet_link(
            title=title,
            start_datetime=start_dt,
            duration_minutes=duration,
            attendees=attendees
        )


# Testing
if __name__ == "__main__":
    agent = MeetAgent()
    
    # Test: Create immediate Meet link
    test_params = {
        "title": "Test Quick Sync",
        "duration_minutes": 30,
        "attendees": []
    }
    
    result = agent.execute(test_params)
    print(json.dumps(result, indent=2))
    
    if result.get("success"):
        print(f"\n🔗 Meet Link: {result['details']['meet_link']}")
