#!/usr/bin/env python3
import sys
import re
import argparse
from datetime import datetime

PLAN_FILE = "plan.md"

def load_plan():
    with open(PLAN_FILE, "r") as f:
        return f.read()

def save_plan(content):
    with open(PLAN_FILE, "w") as f:
        f.write(content)

def list_steps(filter_status=None):
    content = load_plan()
    # Regex to find steps: ### <id>\n- **Title**: <title>\n...- **Status**: <status>
    # We'll stream read to handle it robustly
    lines = content.split('\n')
    steps = []
    current_step = None
    
    for line in lines:
        if line.startswith("### "):
            current_step = {"id": line.strip().split(" ")[1]}
        elif current_step and line.strip().startswith("- **Title**:"):
            current_step["title"] = line.split(":", 1)[1].strip()
        elif current_step and line.strip().startswith("- **Status**:"):
            current_step["status"] = line.split(":", 1)[1].strip()
            if filter_status is None or current_step["status"] == filter_status:
                steps.append(current_step)
            current_step = None # Reset after finding status, assuming status comes after title
            
    # Re-scan for robust gathering if fields are unordered? 
    # Actually, let's use a regex for the whole block if possible, or just parse line by line more carefully.
    # Simpler approach: find lines starting with ###, then look ahead.
    
    # Better approach for list: just regex find all headers and extract info
    pattern = r"### (.*?)\n.*?Title\*\*: (.*?)\n.*?Status\*\*: (.*?)\n"
    matches = re.findall(pattern, content, re.DOTALL)
    
    print(f"{'ID':<30} {'STATUS':<15} {'TITLE'}")
    print("-" * 80)
    for step_id, title, status in matches:
        if filter_status and status != filter_status:
            continue
        print(f"{step_id:<30} {status:<15} {title}")

def update_step_status(step_id, new_status, note=None):
    content = load_plan()
    # We look for the step header, then the Status line below it
    # Pattern: (### step_id\n...?- \*\*Status\*\*: )(.*?)\n
    
    pattern = rf"(### {re.escape(step_id)}\n.*?-\s+\*\*Status\*\*: )([^\n]+)"
    
    # Check if step exists
    if f"### {step_id}" not in content:
        print(f"Error: Step {step_id} not found.")
        return

    # Update status
    def replace_status(match):
        return f"{match.group(1)}{new_status}"
    
    new_content, n = re.subn(pattern, replace_status, content, count=1, flags=re.DOTALL)
    
    if n == 0:
        print(f"Error: Could not update status for {step_id}. Check plan.md format.")
        return

    # Append note if provided
    if note:
        # Notes usually at the end of the block.
        # Find the Notes line
        note_pattern = rf"(### {re.escape(step_id)}.*?-\s+\*\*Notes\*\*: )([^\n]*)"
        def replace_note(match):
            existing = match.group(2)
            if existing:
                return f"{match.group(1)}{existing} | {note}"
            return f"{match.group(1)}{note}"
        new_content = re.sub(note_pattern, replace_note, new_content, count=1, flags=re.DOTALL)

    save_plan(new_content)
    print(f"Updated {step_id} to '{new_status}'")
    
    # If waiting for test, print test instructions
    if new_status == "awaiting test":
        print_test_instructions(step_id, new_content)

def print_test_instructions(step_id, content):
    # Extract test section
    # Regex: ### step_id ... **Tests**: (.*?)- **Notes**
    pattern = rf"### {re.escape(step_id)}.*?- \*\*Tests\*\*:\n(.*?)- \*\*Notes\*\*"
    match = re.search(pattern, content, re.DOTALL)
    if match:
        print("\n=== TEST INSTRUCTIONS ===")
        print(match.group(1).strip())
        print("=========================\n")
    else:
        print("No specific test instructions found.")

def main():
    parser = argparse.ArgumentParser(description="Manage project plan")
    subparsers = parser.add_subparsers(dest="command")
    
    subparsers.add_parser("list-steps")
    
    start_parser = subparsers.add_parser("start-step")
    start_parser.add_argument("step_id")
    
    tested_parser = subparsers.add_parser("mark-tested")
    tested_parser.add_argument("step_id")
    
    awaiting_parser = subparsers.add_parser("mark-awaiting")
    awaiting_parser.add_argument("step_id")

    args = parser.parse_args()
    
    if args.command == "list-steps":
        list_steps()
    elif args.command == "start-step":
        update_step_status(args.step_id, "in progress")
    elif args.command == "mark-tested":
        update_step_status(args.step_id, "done")
    elif args.command == "mark-awaiting":
        update_step_status(args.step_id, "awaiting test")
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
