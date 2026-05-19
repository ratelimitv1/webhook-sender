"""
Webhook Sender - Send custom payloads to webhook URLs.
Supports JSON payloads, templates, and bulk sending.
"""

import os
import sys
import json
import time
from datetime import datetime

try:
    import requests
except ImportError:
    print("Install requests: pip install requests")
    sys.exit(1)

from colorama import Fore, Style, init
init()

# ─────────────────────────────────────────────────────────────────────────────
#  CONFIG
# ─────────────────────────────────────────────────────────────────────────────
TEMPLATES_FILE = "templates.json"
HISTORY_FILE = "history.json"

DEFAULT_TEMPLATES = {
    "simple": {
        "content": "Hello from Webhook Sender!"
    },
    "embed": {
        "embeds": [{
            "title": "Test Embed",
            "description": "This is a test embed sent from Webhook Sender.",
            "color": 5814783,
            "footer": {"text": "Webhook Sender"}
        }]
    },
    "notification": {
        "content": "**Alert**",
        "embeds": [{
            "title": "Notification",
            "description": "Something happened.",
            "color": 16711680
        }]
    }
}

# ─────────────────────────────────────────────────────────────────────────────
#  HELPERS
# ─────────────────────────────────────────────────────────────────────────────
def get_timestamp() -> str:
    return datetime.now().strftime("%H:%M:%S")

def log(log_type: str, message: str):
    timestamp = get_timestamp()
    if log_type == "COP":
        tag = f"{Fore.GREEN}COP{Style.RESET_ALL}"
    elif log_type == "DBG":
        tag = f"{Fore.RED}DBG{Style.RESET_ALL}"
    elif log_type == "WAR":
        tag = f"{Fore.YELLOW}WAR{Style.RESET_ALL}"
    elif log_type == "INF":
        tag = f"{Fore.BLUE}INF{Style.RESET_ALL}"
    elif log_type == "SYS":
        tag = f"{Fore.MAGENTA}SYS{Style.RESET_ALL}"
    else:
        tag = f"{Fore.WHITE}{log_type}{Style.RESET_ALL}"
    print(f"{Fore.WHITE}{timestamp}{Style.RESET_ALL}  {tag}  {Fore.WHITE}{message}{Style.RESET_ALL}")

def load_templates() -> dict:
    if os.path.exists(TEMPLATES_FILE):
        try:
            with open(TEMPLATES_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return DEFAULT_TEMPLATES

def save_templates(templates: dict):
    with open(TEMPLATES_FILE, "w", encoding="utf-8") as f:
        json.dump(templates, f, indent=2)

def save_to_history(url: str, payload: dict, status: int):
    history = []
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                history = json.load(f)
        except Exception:
            pass

    history.append({
        "url": url[:50] + "...",
        "status": status,
        "date": datetime.now().isoformat(),
        "payload_keys": list(payload.keys())
    })

    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history[-50:], f, indent=2)  # keep last 50

# ─────────────────────────────────────────────────────────────────────────────
#  SENDER
# ─────────────────────────────────────────────────────────────────────────────
def send_webhook(url: str, payload: dict) -> dict:
    try:
        headers = {"Content-Type": "application/json"}
        resp = requests.post(url, json=payload, headers=headers, timeout=15)

        save_to_history(url, payload, resp.status_code)

        if resp.status_code in (200, 204):
            return {"success": True, "status": resp.status_code}
        elif resp.status_code == 429:
            retry_after = resp.json().get("retry_after", 5)
            return {"success": False, "status": 429, "retry_after": retry_after}
        else:
            error = ""
            try:
                error = resp.json().get("message", resp.text[:50])
            except Exception:
                error = resp.text[:50]
            return {"success": False, "status": resp.status_code, "error": error}

    except requests.Timeout:
        return {"success": False, "status": 0, "error": "Timeout"}
    except Exception as e:
        return {"success": False, "status": 0, "error": str(e)[:40]}

def send_bulk(url: str, payload: dict, count: int, delay: float):
    success = 0
    failed = 0

    for i in range(count):
        result = send_webhook(url, payload)

        if result["success"]:
            success += 1
            log("COP", f"Sent {i+1}/{count} | status {result['status']}")
        elif result.get("status") == 429:
            retry = result.get("retry_after", 5)
            log("WAR", f"Rate limited | waiting {retry}s")
            time.sleep(retry)
            # Retry
            result = send_webhook(url, payload)
            if result["success"]:
                success += 1
                log("COP", f"Sent {i+1}/{count} | retry success")
            else:
                failed += 1
                log("DBG", f"Failed {i+1}/{count} | {result.get('error', 'Unknown')}")
        else:
            failed += 1
            log("DBG", f"Failed {i+1}/{count} | {result.get('error', 'Unknown')}")

        if i < count - 1:
            time.sleep(delay)

    return success, failed

# ─────────────────────────────────────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────────────────────────────────────
def main():
    if os.name == "nt":
        os.system("")

    os.system('cls' if os.name == 'nt' else 'clear')
    print("")

    log("SYS", "Webhook Sender")
    print("")

    # Mode
    print(f"{Fore.LIGHTBLACK_EX}  Modes:{Style.RESET_ALL}")
    print(f"{Fore.WHITE}  1 - Send single message{Style.RESET_ALL}")
    print(f"{Fore.WHITE}  2 - Send from template{Style.RESET_ALL}")
    print(f"{Fore.WHITE}  3 - Send custom JSON{Style.RESET_ALL}")
    print(f"{Fore.WHITE}  4 - Bulk send{Style.RESET_ALL}")
    print(f"{Fore.WHITE}  5 - View templates{Style.RESET_ALL}")
    print("")

    mode = input(f"{Fore.LIGHTBLACK_EX}[{Fore.WHITE}?{Fore.LIGHTBLACK_EX}]{Style.RESET_ALL} Select mode: ").strip()

    if mode == "5":
        templates = load_templates()
        print("")
        for name, payload in templates.items():
            log("INF", f"{name} | {json.dumps(payload)[:60]}")
        return

    # URL
    url = input(f"{Fore.LIGHTBLACK_EX}[{Fore.WHITE}?{Fore.LIGHTBLACK_EX}]{Style.RESET_ALL} Webhook URL: ").strip()
    if not url:
        log("DBG", "No URL provided")
        return

    if mode == "1":
        message = input(f"{Fore.LIGHTBLACK_EX}[{Fore.WHITE}?{Fore.LIGHTBLACK_EX}]{Style.RESET_ALL} Message: ").strip()
        if not message:
            log("DBG", "No message")
            return

        payload = {"content": message}
        print("")
        result = send_webhook(url, payload)

        if result["success"]:
            log("COP", f"Sent | status {result['status']}")
        else:
            log("DBG", f"Failed | {result.get('error', 'Unknown')}")

    elif mode == "2":
        templates = load_templates()
        print("")
        for name in templates:
            print(f"  {Fore.WHITE}{name}{Style.RESET_ALL}")
        print("")

        template_name = input(f"{Fore.LIGHTBLACK_EX}[{Fore.WHITE}?{Fore.LIGHTBLACK_EX}]{Style.RESET_ALL} Template name: ").strip()
        if template_name not in templates:
            log("DBG", "Template not found")
            return

        payload = templates[template_name]
        print("")
        result = send_webhook(url, payload)

        if result["success"]:
            log("COP", f"Sent | template '{template_name}' | status {result['status']}")
        else:
            log("DBG", f"Failed | {result.get('error', 'Unknown')}")

    elif mode == "3":
        print(f"{Fore.LIGHTBLACK_EX}  Enter JSON payload (single line):{Style.RESET_ALL}")
        json_input = input("  > ").strip()
        try:
            payload = json.loads(json_input)
        except json.JSONDecodeError:
            log("DBG", "Invalid JSON")
            return

        print("")
        result = send_webhook(url, payload)

        if result["success"]:
            log("COP", f"Sent | status {result['status']}")
        else:
            log("DBG", f"Failed | {result.get('error', 'Unknown')}")

    elif mode == "4":
        message = input(f"{Fore.LIGHTBLACK_EX}[{Fore.WHITE}?{Fore.LIGHTBLACK_EX}]{Style.RESET_ALL} Message: ").strip()
        if not message:
            log("DBG", "No message")
            return

        try:
            count_input = input(f"{Fore.LIGHTBLACK_EX}[{Fore.WHITE}?{Fore.LIGHTBLACK_EX}]{Style.RESET_ALL} Count (Default: 5): ").strip()
            count = int(count_input) if count_input else 5
        except ValueError:
            count = 5

        try:
            delay_input = input(f"{Fore.LIGHTBLACK_EX}[{Fore.WHITE}?{Fore.LIGHTBLACK_EX}]{Style.RESET_ALL} Delay between sends in seconds (Default: 1.0): ").strip()
            delay = float(delay_input) if delay_input else 1.0
        except ValueError:
            delay = 1.0

        payload = {"content": message}
        print("")
        log("INF", f"Sending {count} messages | delay {delay}s")
        print("")

        success, failed = send_bulk(url, payload, count, delay)

        print("")
        log("COP", f"Success | {success}")
        log("DBG", f"Failed | {failed}")

    else:
        log("DBG", "Invalid mode")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("")
        log("WAR", "Interrupted")
