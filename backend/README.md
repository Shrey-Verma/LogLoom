# Backend API Endpoints

This document provides example `curl` commands for interacting with the API endpoints defined in `backend/main.py`.

**Note:** These examples assume the server is running on `http://localhost:9999`. Replace placeholders like `{user_id}`, `{email_id}`, and `{id}` with actual values.

## Endpoints

### Root

Get a simple greeting message.

```bash
curl https://executive-ai-assistant-x22d.onrender.com/
```

### Email

#### Get Email by ID

Retrieve a specific email and its thread.

```bash
# Replace {email_id} with an actual email ID
curl https://executive-ai-assistant-x22d.onrender.com/email/{email_id}
```

#### Get Unread Emails

Get a list of unread emails for a user, optionally filtered by the last N hours.

```bash
# Replace {user_id} with an actual user ID

# Default (last 12 hours)
curl https://executive-ai-assistant-x22d.onrender.com/email/{user_id}/unread

# Specify last hours (e.g., 24)
curl https://executive-ai-assistant-x22d.onrender.com/email/{user_id}/unread?last_hours=24
```


#### Get Unread Emails Count (Last N Hours)

Get the count of unread emails received within the last N hours.

```bash
# Replace {user_id} with an actual user ID
# Replace {last_hours} with the desired number of hours
curl https://executive-ai-assistant-x22d.onrender.com/email/{user_id}/last/{last_hours}
```

#### Reply to Email

Send a reply to a specific email.

```bash
# Replace {user_id} with an actual user ID
curl -X POST https://executive-ai-assistant-x22d.onrender.com/email/{user_id}/reply \
-H "Content-Type: application/json" \
-d '{
    "email_id": "196505052189b38d",
    "reply_text": "Thanks for the update!",
    "draft": false
}'
```

### Calendar

#### Get Today's Meetings

Get the calendar events scheduled for today for a specific user.

```bash
# Replace {user_id} with an actual user ID
curl https://executive-ai-assistant-x22d.onrender.com/calendar/{user_id}/today
```

#### Get Week's Meetings

Get the calendar events scheduled for the current week for a specific user.

```bash
# Replace {user_id} with an actual user ID
curl https://executive-ai-assistant-x22d.onrender.com/calendar/{user_id}/week
```

#### Schedule Meeting

Schedule a new meeting in the user's calendar.

```bash
# Replace {user_id} with an actual user ID
curl -X POST https://executive-ai-assistant-x22d.onrender.com/calendar/{user_id}/schedule \
-H "Content-Type: application/json" \
-d '{
    "meeting_title": "Project Sync",
    "start_time": "2024-07-26T10:00:00Z",
    "end_time": "2024-07-26T10:30:00Z",
    "description": "Discuss project progress.",
    "attendees": ["attendee1@example.com", "attendee2@example.com"]
}'
```
*(Note: Ensure `start_time` and `end_time` use a format parsable by the API, typically ISO 8601)*

### Webhooks

#### Gmail Poll Webhook

Trigger polling for new emails.

```bash
# Replace {id} with an actual ID (e.g., user or connection identifier)

# Default (don't include emails sent by me)
curl https://executive-ai-assistant-x22d.onrender.com/webhook/gmail/{id}

# Include emails sent by me
curl https://executive-ai-assistant-x22d.onrender.com/webhook/gmail/{id}?sent_by_me=true
``` 