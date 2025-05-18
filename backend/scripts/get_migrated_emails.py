import json
import os
from typing import List

from gmail.email_utils import pre_process_email
from models import GmailMessage


def get_all_migrated_emails() -> List[GmailMessage]:
    """Read all migrated email files and return a list of GmailMessage objects.

    Returns:
    -------
        List[GmailMessage]: List of GmailMessage objects from all migrated files.
    """
    all_emails = []
    migrated_dir = "migrated_emails"

    # Check if directory exists
    if not os.path.exists(migrated_dir):
        return []

    # Get all json files in the migrated_emails directory
    json_files = [f for f in os.listdir(migrated_dir) if f.endswith(".json")]

    # Read each file and parse the emails
    for json_file in json_files:
        file_path = os.path.join(migrated_dir, json_file)
        try:
            with open(file_path, "r") as f:
                email_dicts = json.load(f)
                # Convert each dict back to a GmailMessage object
                emails = [
                    GmailMessage.model_validate(email_dict)
                    for email_dict in email_dicts
                ]
                all_emails.extend(emails)
        except Exception as e:
            print(f"Error reading file {file_path}: {e}")
            continue

    # Save all emails to a single JSON file
    try:
        # Convert all emails to JSON-serializable format

        all_email_dicts = [
            pre_process_email(message=email, extract_attachments=False).model_dump(
                mode="json"
            )
            for email in all_emails
        ]

        # Write to all_emails.json file
        with open("all_emails.json", "w") as f:
            json.dump(all_email_dicts, f, indent=2)
    except Exception as e:
        print(f"Error saving all_emails.json: {e}")

    return all_emails


if __name__ == "__main__":
    emails = get_all_migrated_emails()
    # Sort emails by timestamp
    emails.sort(key=lambda email: email.timestamp)
    last_email = emails[len(emails) - 1]
    print(f"Last email date: {last_email.timestamp}")

    print(f"Found {len(emails)} emails in migrated files")
