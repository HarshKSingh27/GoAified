"""Generate fictional demonstration HR and IT policy PDFs using ReportLab."""

from pathlib import Path
from typing import Dict, List, Tuple
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer

ROOT_DIR = Path(__file__).resolve().parent.parent
DOCUMENTS_DIR = ROOT_DIR / "documents"

DISCLAIMER = (
    "FICTIONAL DEMONSTRATION POLICY — FOR AI ENGINEERING ASSESSMENT ONLY. "
    "This document does not represent real company policies."
)

POLICY_DATA: List[Tuple[str, str, str, List[Tuple[str, List[str]]]]] = [
    (
        "hr",
        "leave_policy.pdf",
        "Employee Leave Policy",
        [
            (
                "Section 1: Purpose and Scope",
                [
                    "This policy outlines annual leave entitlements, carry-forward rules, and approval workflows for all full-time employees at Acme Demo Corp.",
                    "Leave balances are tracked in the central HR database and updated upon approval by a reporting manager.",
                ],
            ),
            (
                "Section 2: Leave Categories and Annual Entitlements",
                [
                    "1. Casual Leave (CL): Employees receive 12 days of Casual Leave per calendar year, credited at 1 day per month. Unused Casual Leave CANNOT be carried forward to the next calendar year and lapses on December 31.",
                    "2. Sick Leave (SL): Employees receive 10 days of Sick Leave per calendar year for medical illness or recovery. A medical certificate is required for absences exceeding 2 consecutive working days. Unused Sick Leave cannot be carried forward or encashed.",
                    "3. Earned Leave (EL): Employees accrue 15 days of Earned Leave per calendar year (1.25 days per month). Unused Earned Leave CAN be carried forward to the next calendar year, up to a maximum cumulative cap of 30 days.",
                ],
            ),
            (
                "Section 3: Leave Application and Approval",
                [
                    "Planned Casual or Earned Leave must be submitted at least 3 business days in advance via the HR Portal.",
                    "Emergency Sick Leave must be reported to the reporting manager before 10:00 AM on the day of absence.",
                ],
            ),
        ],
    ),
    (
        "hr",
        "attendance_policy.pdf",
        "Attendance and Working Hours Policy",
        [
            (
                "Section 1: Standard Working Hours",
                [
                    "Standard business hours are 9:00 AM to 6:00 PM local time, Monday through Friday, including a 1-hour lunch break.",
                    "Core collaboration hours are 10:30 AM to 4:00 PM, during which all employees must be reachable on company communication channels.",
                ],
            ),
            (
                "Section 2: Attendance Logging and Late Arrivals",
                [
                    "Employees must log daily attendance via the HR Portal or badge swipe when working on-site.",
                    "Occasional late arrivals (up to 30 minutes) must be communicated to the team lead. Repeated unapproved tardiness may result in half-day leave deduction.",
                ],
            ),
        ],
    ),
    (
        "hr",
        "work_from_home_policy.pdf",
        "Work From Home (WFH) and Hybrid Work Policy",
        [
            (
                "Section 1: Hybrid Work Eligibility",
                [
                    "Full-time employees who have completed their 90-day onboarding period are eligible for hybrid work arrangements.",
                    "Eligible employees may Work From Home (WFH) up to 2 days per week with prior approval from their reporting manager.",
                ],
            ),
            (
                "Section 2: WFH Expectations and Security",
                [
                    "Employees working from home must maintain a quiet, ergonomically safe workspace with reliable high-speed internet.",
                    "All company work must be performed on company-issued laptops connected through the corporate VPN. Public Wi-Fi without VPN is strictly prohibited.",
                    "Temporary full-remote WFH requests (more than 2 days per week) require written approval from both the department head and HR.",
                ],
            ),
        ],
    ),
    (
        "hr",
        "employee_conduct_policy.pdf",
        "Employee Code of Conduct",
        [
            (
                "Section 1: Professional Workplace Standards",
                [
                    "All employees are expected to maintain a respectful, inclusive, and harassment-free workplace.",
                    "Discrimination, bullying, or retaliation of any kind is strictly prohibited and subject to disciplinary action.",
                ],
            ),
            (
                "Section 2: Confidentiality and Data Privacy",
                [
                    "Employees must protect confidential company and colleague information, including personal identification numbers, salary details, and customer data.",
                    "Unauthorized access, querying, or sharing of another employee's private HR records is a serious policy violation.",
                ],
            ),
        ],
    ),
    (
        "it",
        "vpn_troubleshooting.pdf",
        "Corporate VPN Setup and Troubleshooting Guide",
        [
            (
                "Section 1: VPN Access Requirements",
                [
                    "Remote access to internal company resources requires the AcmeConnect VPN client with Multi-Factor Authentication (MFA).",
                    "Ensure your corporate laptop OS and VPN client are updated to the latest approved version.",
                ],
            ),
            (
                "Section 2: Resetting Your VPN Password",
                [
                    "To reset your VPN password: 1. Navigate to the IT Self-Service Portal at https://sso.acmedemo.internal. 2. Click 'Forgot or Reset VPN Password'. 3. Verify your identity using your registered MFA authenticator app. 4. Create a new 14-character password meeting complexity rules. 5. Wait 5 minutes for directory sync, then reconnect AcmeConnect VPN.",
                    "If your account is locked after 5 failed attempts, wait 15 minutes for automatic unlock or open an IT Helpdesk ticket.",
                ],
            ),
            (
                "Section 3: Common Connection Errors",
                [
                    "Error 403 / Auth Failed: Verify your MFA push notification was approved and your system clock is synced automatically.",
                    "Error 504 / Timeout: Switch from IPv6-only networks or restart the AcmeConnect service, then test connectivity.",
                ],
            ),
        ],
    ),
    (
        "it",
        "password_reset_policy.pdf",
        "Enterprise Password and Authentication Policy",
        [
            (
                "Section 1: Password Complexity and Rotation",
                [
                    "All corporate Single Sign-On (SSO) and VPN passwords must be at least 14 characters long and include uppercase, lowercase, numeric, and special characters.",
                    "Passwords must not reuse any of the previous 10 passwords and must be rotated every 180 days or immediately upon suspected compromise.",
                ],
            ),
            (
                "Section 2: Self-Service Password Reset",
                [
                    "Employees can reset forgotten SSO or email passwords 24/7 via the IT Self-Service Portal using hardware security keys or the corporate MFA app.",
                    "IT Helpdesk staff will never ask for your password or MFA one-time code.",
                ],
            ),
        ],
    ),
    (
        "it",
        "device_security_policy.pdf",
        "Corporate Device Security Policy",
        [
            (
                "Section 1: Endpoint Protection and Encryption",
                [
                    "All company-issued laptops must have full-disk encryption (BitLocker or FileVault) enabled and active endpoint detection software.",
                    "Auto-lock must be configured for no longer than 5 minutes of inactivity.",
                ],
            ),
            (
                "Section 2: Lost or Stolen Devices",
                [
                    "Report any lost or stolen corporate device to the IT Security team within 1 hour of discovery so remote wipe and credential revocation can be initiated immediately.",
                    "Personal USB storage devices are disabled by default on corporate workstations to prevent data exfiltration.",
                ],
            ),
        ],
    ),
]


def build_pdf(
    output_path: Path, title: str, sections: List[Tuple[str, List[str]]]
) -> None:
    """Create a multi-section PDF document with clear disclaimer and page breaks."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=LETTER,
        rightMargin=0.75 * inch,
        leftMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
        title=title,
    )
    styles = getSampleStyleSheet()
    disclaimer_style = ParagraphStyle(
        "Disclaimer",
        parent=styles["Normal"],
        fontSize=9,
        textColor="#991B1B",
        spaceAfter=12,
    )
    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=13,
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "BodyTextCustom",
        parent=styles["Normal"],
        fontSize=10.5,
        leading=15,
        spaceAfter=8,
    )

    story = [
        Paragraph(f"<b>{DISCLAIMER}</b>", disclaimer_style),
        Paragraph(title, styles["Title"]),
        Spacer(1, 12),
    ]

    for idx, (section_title, paragraphs) in enumerate(sections):
        if idx > 0 and idx % 2 == 0:
            story.append(PageBreak())
            story.append(Paragraph(f"<b>{DISCLAIMER}</b>", disclaimer_style))
        story.append(Paragraph(section_title, heading_style))
        for p in paragraphs:
            story.append(Paragraph(p, body_style))

    doc.build(story)


def generate_all_policies() -> List[Path]:
    """Generate all 7 fictional HR and IT policy PDFs."""
    created: List[Path] = []
    for category, filename, title, sections in POLICY_DATA:
        out = DOCUMENTS_DIR / category / filename
        build_pdf(out, title, sections)
        created.append(out)
    return created


if __name__ == "__main__":
    files = generate_all_policies()
    for f in files:
        print(f"Generated: {f}")
