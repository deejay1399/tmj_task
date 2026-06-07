# TMJ Quiet Tutor Detector

This project identifies tutors who have not had a recorded tutoring session within a configurable inactivity threshold.

It reads tutor roster data from `tutors.csv`, session history from `sessions.csv`, matches session names back to the roster, and writes a quiet tutor report to `quiet_tutors.csv`.

## Files

| File | Purpose |
| --- | --- |
| `quiet_tutors.py` | Main Python script |
| `tutors.csv` | Tutor roster input |
| `sessions.csv` | Tutoring session history input |
| `quiet_tutors.csv` | Generated quiet tutor report |
| `test_quiet_tutors.py` | Unit tests for matching and report logic |

## Requirements

- Python 3.10 or newer
- No external Python packages required

## How to Run

From the project folder:

```bash
python3 quiet_tutors.py
```

The script prints a terminal summary and updates:

```text
quiet_tutors.csv
```

## Command Options

```bash
python3 quiet_tutors.py --sessions sessions.csv --tutors tutors.csv --reference-date 2026-05-29 --threshold-days 21 --output quiet_tutors.csv
```

Available options:

| Option | Default | Description |
| --- | --- | --- |
| `--sessions` | `sessions.csv` | Session history CSV |
| `--tutors` | `tutors.csv` | Tutor roster CSV |
| `--reference-date` | `2026-05-29` | Date used to calculate inactivity |
| `--threshold-days` | `21` | Minimum inactive days before a tutor is reported |
| `--output` | `quiet_tutors.csv` | Output report filename |

## Matching Approach

The script handles common name variations in the session log:

- Exact matches, including capitalization and spacing differences
- Initial or shortened first names, such as `M. Santos` or `Ben Cruz`
- Fuzzy spelling corrections, such as `Jose Vilanueva` to `Jose Villanueva`

Unmatched session names are shown in the terminal output so they can be reviewed manually.

## Output Columns

The generated report includes:

- `tutor_id`
- `name`
- `subject`
- `phone`
- `email`
- `last_session`
- `days_inactive`
- `urgency`

Urgency levels:

| Level | Rule |
| --- | --- |
| `CRITICAL` | Never seen or inactive for 90+ days |
| `HIGH` | Inactive for 42+ days |
| `QUIET` | Inactive for 21+ days |

## Validation

Run the tests:

```bash
python3 -m unittest -v
```

Check syntax only:

```bash
python3 -m py_compile quiet_tutors.py
```

## Current Result

Using the included CSV files and the reference date `2026-05-29`, the script finds 7 quiet tutors and 0 unmatched session rows.
