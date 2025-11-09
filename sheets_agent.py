"""
Sheets Agent (sheets_agent.py)
Handles Google Sheets Kanban board operations: move tasks between New/Working/Finished columns
"""
import os
import json
from typing import Dict, Any, List, Optional
from datetime import datetime

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

import config


class SheetsAgent:
    def __init__(self):
        self.spreadsheet_id = getattr(config, "GOOGLE_SHEETS_ID", "")
        self.service = self._initialize_service()
        
        # Column mapping for Kanban board
        self.columns = {
            "new": "A",
            "working": "B",
            "finished": "C"
        }
        
        # Headers row
        self.headers_row = 1
        self.data_start_row = 2
    
    def _initialize_service(self):
        """Initialize Google Sheets API service"""
        creds_file = getattr(config, "GOOGLE_SERVICE_ACCOUNT_FILE", "service_account.json")
        
        if not os.path.exists(creds_file):
            print(f"[SHEETS] Warning: {creds_file} not found. Create service account credentials.")
            return None
        
        try:
            creds = service_account.Credentials.from_service_account_file(
                creds_file,
                scopes=['https://www.googleapis.com/auth/spreadsheets']
            )
            
            service = build('sheets', 'v4', credentials=creds)
            print("[SHEETS] Successfully initialized Google Sheets API")
            return service
            
        except Exception as e:
            print(f"[SHEETS] Failed to initialize: {e}")
            return None
    
    def setup_kanban_board(self) -> Dict[str, Any]:
        """Initialize Kanban board with headers if not exists"""
        if not self.service or not self.spreadsheet_id:
            return {"success": False, "message": "Service not initialized"}
        
        try:
            # Set headers
            headers = [["New", "Working", "Finished"]]
            
            self.service.spreadsheets().values().update(
                spreadsheetId=self.spreadsheet_id,
                range="A1:C1",
                valueInputOption="RAW",
                body={"values": headers}
            ).execute()
            
            # Format headers (bold, background color)
            requests = [{
                "repeatCell": {
                    "range": {
                        "sheetId": 0,
                        "startRowIndex": 0,
                        "endRowIndex": 1,
                        "startColumnIndex": 0,
                        "endColumnIndex": 3
                    },
                    "cell": {
                        "userEnteredFormat": {
                            "backgroundColor": {"red": 0.2, "green": 0.3, "blue": 0.5},
                            "textFormat": {"bold": True, "foregroundColor": {"red": 1, "green": 1, "blue": 1}},
                            "horizontalAlignment": "CENTER"
                        }
                    },
                    "fields": "userEnteredFormat(backgroundColor,textFormat,horizontalAlignment)"
                }
            }]
            
            self.service.spreadsheets().batchUpdate(
                spreadsheetId=self.spreadsheet_id,
                body={"requests": requests}
            ).execute()
            
            return {"success": True, "message": "Kanban board initialized"}
            
        except HttpError as e:
            return {"success": False, "message": f"Setup failed: {str(e)}"}
    
    def get_column_tasks(self, column: str) -> List[str]:
        """Get all tasks in a specific column"""
        if not self.service or not self.spreadsheet_id:
            return []
        
        column = column.lower()
        if column not in self.columns:
            return []
        
        col_letter = self.columns[column]
        range_name = f"{col_letter}{self.data_start_row}:{col_letter}"
        
        try:
            result = self.service.spreadsheets().values().get(
                spreadsheetId=self.spreadsheet_id,
                range=range_name
            ).execute()
            
            values = result.get('values', [])
            return [row[0] for row in values if row]
            
        except HttpError as e:
            print(f"[SHEETS] Error reading column {column}: {e}")
            return []
    
    def add_task(self, task_description: str, column: str = "new") -> Dict[str, Any]:
        """Add a new task to specified column"""
        if not self.service or not self.spreadsheet_id:
            return {
                "success": False,
                "message": "Service not initialized",
                "details": {}
            }
        
        column = column.lower()
        if column not in self.columns:
            return {
                "success": False,
                "message": f"Invalid column: {column}. Must be new/working/finished",
                "details": {}
            }
        
        col_letter = self.columns[column]
        
        # Find next empty row in column
        existing = self.get_column_tasks(column)
        next_row = self.data_start_row + len(existing)
        
        range_name = f"{col_letter}{next_row}"
        
        try:
            # Add timestamp to task
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
            task_with_timestamp = f"[{timestamp}] {task_description}"
            
            self.service.spreadsheets().values().update(
                spreadsheetId=self.spreadsheet_id,
                range=range_name,
                valueInputOption="RAW",
                body={"values": [[task_with_timestamp]]}
            ).execute()
            
            return {
                "success": True,
                "agent": "SHEETS",
                "message": f"Task added to '{column.upper()}' column",
                "details": {
                    "task": task_description,
                    "column": column,
                    "row": next_row,
                    "full_text": task_with_timestamp
                }
            }
            
        except HttpError as e:
            return {
                "success": False,
                "agent": "SHEETS",
                "message": f"Failed to add task: {str(e)}",
                "details": {}
            }
    
    def find_task_in_columns(self, task_identifier: str) -> Optional[Dict[str, Any]]:
        """Find a task across all columns using fuzzy matching"""
        task_lower = task_identifier.lower()
        
        for column_name in ["new", "working", "finished"]:
            tasks = self.get_column_tasks(column_name)
            for i, task in enumerate(tasks):
                # Fuzzy match - check if identifier is in task or task is in identifier
                if task_lower in task.lower() or task.lower() in task_lower:
                    return {
                        "task": task,
                        "column": column_name,
                        "index": i,
                        "row": self.data_start_row + i
                    }
        
        return None
    
    def move_task(self, task_identifier: str, from_column: str = None, to_column: str = "working") -> Dict[str, Any]:
        """
        Move a task from one column to another.
        If from_column is not specified, will search all columns for the task.
        """
        if not self.service or not self.spreadsheet_id:
            return {"success": False, "message": "Service not initialized"}
        
        to_column = to_column.lower()
        if to_column not in self.columns:
            return {"success": False, "message": f"Invalid destination column: {to_column}"}
        
        # If from_column not specified, search all columns
        if not from_column:
            task_info = self.find_task_in_columns(task_identifier)
            if not task_info:
                return {
                    "success": False,
                    "message": f"Task '{task_identifier}' not found in any column",
                    "details": {}
                }
            
            matching_task = task_info["task"]
            from_column = task_info["column"]
            matching_index = task_info["index"]
        else:
            # Search in specific column
            from_column = from_column.lower()
            if from_column not in self.columns:
                return {"success": False, "message": f"Invalid source column: {from_column}"}
            
            # Get tasks from source column
            from_tasks = self.get_column_tasks(from_column)
            
            # Find matching task (fuzzy match)
            matching_task = None
            matching_index = -1
            
            task_lower = task_identifier.lower()
            for i, task in enumerate(from_tasks):
                if task_lower in task.lower() or task.lower() in task_lower:
                    matching_task = task
                    matching_index = i
                    break
            
            if not matching_task:
                return {
                    "success": False,
                    "message": f"Task '{task_identifier}' not found in '{from_column}' column",
                    "details": {}
                }
        
        # Remove from source column
        from_row = self.data_start_row + matching_index
        from_range = f"{self.columns[from_column]}{from_row}"
        
        try:
            # Clear source cell
            self.service.spreadsheets().values().clear(
                spreadsheetId=self.spreadsheet_id,
                range=from_range
            ).execute()
            
            # Add to destination column with move timestamp
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
            moved_task = f"{matching_task} → moved to {to_column.upper()} at {timestamp}"
            
            # Find next row in destination
            to_tasks = self.get_column_tasks(to_column)
            to_row = self.data_start_row + len(to_tasks)
            to_range = f"{self.columns[to_column]}{to_row}"
            
            self.service.spreadsheets().values().update(
                spreadsheetId=self.spreadsheet_id,
                range=to_range,
                valueInputOption="RAW",
                body={"values": [[moved_task]]}
            ).execute()
            
            return {
                "success": True,
                "agent": "SHEETS",
                "message": f"Task moved from '{from_column.upper()}' to '{to_column.upper()}'",
                "details": {
                    "task": matching_task,
                    "from_column": from_column,
                    "to_column": to_column,
                    "updated_text": moved_task
                }
            }
            
        except HttpError as e:
            return {
                "success": False,
                "agent": "SHEETS",
                "message": f"Failed to move task: {str(e)}",
                "details": {}
            }
    
    def execute(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Main execution method called by main agent.
        Expected params format:
        {
            "action": "add" | "move" | "list",
            "task_description": "task text" (for add),
            "task_identifier": "partial task text" (for move),
            "column": "new" | "working" | "finished",
            "from_column": "new" (for move),
            "to_column": "working" (for move)
        }
        """
        action = params.get("action", "add")
        
        if action == "add":
            task_desc = params.get("task_description", "")
            column = params.get("column", "new")
            
            if not task_desc:
                return {
                    "success": False,
                    "agent": "SHEETS",
                    "message": "No task description provided",
                    "details": {}
                }
            
            return self.add_task(task_desc, column)
        
        elif action == "move":
            task_id = params.get("task_identifier", "")
            from_col = params.get("from_column")  # Can be None for auto-detect
            to_col = params.get("to_column", "working")
            
            if not task_id:
                return {
                    "success": False,
                    "agent": "SHEETS",
                    "message": "No task identifier provided",
                    "details": {}
                }
            
            # Auto-detect source column if not provided
            return self.move_task(task_id, from_col, to_col)
        
        elif action == "list":
            column = params.get("column", "all")
            
            if column == "all":
                tasks = {
                    "new": self.get_column_tasks("new"),
                    "working": self.get_column_tasks("working"),
                    "finished": self.get_column_tasks("finished")
                }
            else:
                tasks = {column: self.get_column_tasks(column)}
            
            return {
                "success": True,
                "agent": "SHEETS",
                "message": "Tasks retrieved",
                "details": {"tasks": tasks}
            }
        
        else:
            return {
                "success": False,
                "agent": "SHEETS",
                "message": f"Unknown action: {action}",
                "details": {}
            }


# Testing
if __name__ == "__main__":
    agent = SheetsAgent()
    
    # Test: Setup board
    # result = agent.setup_kanban_board()
    # print("Setup:", json.dumps(result, indent=2))
    
    # Test: Add task
    test_params = {
        "action": "add",
        "task_description": "Implement login API endpoint",
        "column": "new"
    }
    
    result = agent.execute(test_params)
    print(json.dumps(result, indent=2))
