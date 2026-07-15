import re

SECTION_NAMES = [
    "Attendees",
    "Summary",
    "Completed Work",
    "Key Points",
    "Decisions",
    "Action Items",
    "Pending Issues",
    "Meeting Title",
    "Date"
]

COMPLETED_WORDS = [
    "completed",
    "configured",
    "migrated",
    "finished",
    "deployed",
    "implemented",
    "running",
    "successfully"
]

FUTURE_WORDS = [
    "will",
    "i'll",
    "plan to",
    "target",
    "aim",
    "should",
    "next",
    "need to",
    "needs",
    "pending",
    "blocked",
    "waiting",
    "awaiting"
]

PENDING_KEYWORDS = [
    "waiting",
    "awaiting",
    "incomplete",
    "requires",
    "remaining",
    "blocked",
    "dependency",
    "pending",
    "risk",
    "issue",
    "concern",
    "limited by",
    "depends on",
    "unresolved"
]

FORBIDDEN_SECTIONS = [
    "Rules:",
    "Instructions:",
    "Assumptions:",
    "Notes:"
]


def remove_prompt_leakage(mom: str) -> str:
    lines = []

    for line in mom.splitlines():

        if any(
            line.strip().startswith(section)
            for section in FORBIDDEN_SECTIONS
        ):
            continue

        lines.append(line)

    return "\n".join(lines)


def extract_section(mom: str, section_name: str) -> str:

    escaped = [re.escape(s) for s in SECTION_NAMES]
    next_sections = "|".join(escaped)

    pattern = (
        rf"\*\*{re.escape(section_name)}:\*\*"
        rf"\s*(.*?)"
        rf"(?=\n\s*\*\*(?:{next_sections}):\*\*|\Z)"
    )

    match = re.search(
        pattern,
        mom,
        flags=re.DOTALL | re.IGNORECASE
    )

    return match.group(1).strip() if match else ""


def validate_meeting_title(mom: str) -> None:
    # Extracted title validation without print statements
    extract_section(mom, "Meeting Title")


def extract_valid_dates(transcript: str) -> list[str]:

    matches = re.findall(
        r"""
        by\s+the\s+end\s+of\s+today|
        end\s+of\s+today|
        end\s+of\s+this\s+week|
        end\s+of\s+this\s+month|
        end\s+of\s+this\s+quarter|
        end\s+of\s+this\s+year|
        tomorrow|
        next\s+\w+(?:,\s*\d+\s+\w+\s+\d{4})?|
        before\s+\w+|
        monday|tuesday|wednesday|thursday|friday|saturday|sunday|
        \d{1,2}\s+\w+\s+\d{4}
        """,
        transcript,
        flags=re.IGNORECASE | re.VERBOSE
    )

    return [match.strip().lower() for match in matches]


def ensure_pending_issues(
    transcript: str,
    mom: str
) -> str:

    pending_section = extract_section(
        mom,
        "Pending Issues"
    )

    if (
        pending_section and
        "not mentioned" not in pending_section.lower()
    ):
        return mom

    pending_items = []

    for line in transcript.splitlines():

        lower_line = line.lower()

        if any(
            keyword in lower_line
            for keyword in PENDING_KEYWORDS
        ):

            cleaned = line.strip()

            if cleaned and cleaned not in pending_items:
                pending_items.append(cleaned)

    if not pending_items:
        return mom

    replacement = (
        "**Pending Issues:**\n\n" +
        "\n".join(
            f"- {item}"
            for item in pending_items
        )
    )

    mom = re.sub(
        r"\*\*Pending Issues:\*\*\s*[-*]?\s*Not mentioned\.?",
        replacement,
        mom,
        flags=re.IGNORECASE
    )

    return mom

def find_duplicate_items(mom: str) -> None:
    sections = [
        "Completed Work",
        "Decisions",
        "Action Items",
        "Pending Issues"
    ]

    items = {}

    for section in sections:
        content = extract_section(mom, section)

        for line in content.splitlines():
            line = line.strip("- ").strip()

            if len(line) < 20:
                continue

            if line not in items:
                items[line] = section


def validate_action_items(
    transcript: str,
    mom: str
) -> str:

    valid_dates = [
        date.lower().strip()
        for date in extract_valid_dates(transcript)
    ]

    validated = []

    for line in mom.splitlines():

        # Skip non-table lines
        if "|" not in line:
            validated.append(line)
            continue

        # Skip separator rows
        if "---" in line:
            validated.append(line)
            continue

        columns = [
            col.strip()
            for col in line.strip().strip("|").split("|")
        ]

        # Skip header row
        if (
            len(columns) >= 1 and
            columns[0].lower() == "task"
        ):
            validated.append(line)
            continue

        # Process only Task | Owner | Deadline rows
        if len(columns) != 3:
            validated.append(line)
            continue

        task, owner, deadline = columns

        owner = owner or "Not mentioned"
        deadline = deadline or "Not mentioned"

        if deadline.lower() != "not mentioned":

            deadline_lower = deadline.lower()

            is_valid = any(
                valid_date in deadline_lower
                or deadline_lower in valid_date
                for valid_date in valid_dates
            )

            if not is_valid:
                deadline = "Not mentioned"

        validated.append(
            f"| {task} | {owner} | {deadline} |"
        )

    return "\n".join(validated)

def repair_action_items_table(mom: str) -> str:

    pattern = (
        r"(\*\*Action Items:\*\*\s*"
        r"\n\|.*?\|\n"
        r"\|.*?\|\n)"
        r"((?:\n?-\s.*)+)"
    )

    match = re.search(
        pattern,
        mom,
        flags=re.DOTALL
    )

    if not match:
        return mom

    table_header = match.group(1)
    bullets = match.group(2)

    rows = []

    for line in bullets.splitlines():

        line = line.strip()

        if not line.startswith("- "):
            continue

        item = line[2:].strip()

        owner = "Not mentioned"
        deadline = "Not mentioned"

        extracted = re.search(
            r"\((.*?)\s*-\s*(.*?)\)$",
            item
        )

        if extracted:
            owner = extracted.group(1).strip()
            deadline = extracted.group(2).strip()

            item = re.sub(
                r"\s*\(.*?\)$",
                "",
                item
            ).strip()

        rows.append(
            f"| {item} | {owner} | {deadline} |"
        )

    replacement = table_header + "\n" + "\n".join(rows)

    return mom.replace(match.group(0), replacement)

def warn_misclassified_content(mom: str) -> None:

    completed_work = extract_section(
        mom,
        "Completed Work"
    )

    decisions = extract_section(
        mom,
        "Decisions"
    )

    for line in completed_work.splitlines():

        line = line.strip()

        if (
            not line
            or line.startswith("**")
            or line.startswith("|")
            or line.startswith("---")
        ):
            continue

        if ":" in line and not line.startswith("-"):
            continue


    for line in decisions.splitlines():

        line = line.strip()

        if (
            not line
            or line.startswith("**")
            or line.startswith("|")
            or line.startswith("---")
        ):
            continue

        if ":" in line and not line.startswith("-"):
            continue


def remove_footer_text(mom: str) -> str:

    patterns = [
        r"\n---.*$",
        r"\nThis Minutes of Meeting.*$"
    ]

    for pattern in patterns:
        mom = re.sub(
            pattern,
            "",
            mom,
            flags=re.IGNORECASE | re.DOTALL
        )

    return mom.strip()

def validate_mom(
    transcript: str,
    mom: str
) -> str:

    mom = remove_prompt_leakage(mom)

    validate_meeting_title(mom)

    mom = ensure_pending_issues(
        transcript,
        mom
    )

    mom = repair_action_items_table(mom)

    mom = validate_action_items(
        transcript,
        mom
    )

    find_duplicate_items(mom)

    warn_misclassified_content(mom)

    mom = remove_footer_text(mom)

    return mom.strip()