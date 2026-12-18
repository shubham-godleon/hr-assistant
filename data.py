"""Synthetic HR data. Nothing here is real."""

# (source, applies_to, content)
CHUNKS = [
    ("leave-policy", "all", "Employees get 7 casual leaves per year. Unused casual leaves expire on 31 December."),
    ("sick-leave-policy", "full_time", "Full-time employees get 10 sick leaves per year. A medical certificate is required for sick leave longer than 2 consecutive days."),
    ("intern-leave-policy", "intern", "Interns get 1 casual leave per month. Interns do not get sick leave and cannot carry leave over."),
    ("earned-leave-policy", "full_time", "Full-time employees earn 1.5 days of earned leave per month. Up to 20 earned leave days can be carried over to the next year."),
    ("maternity-policy", "full_time", "Full-time employees are eligible for 26 weeks of paid maternity leave. Paternity leave is 2 weeks."),
    ("notice-policy", "full_time", "The notice period for all full-time employees is 60 days."),
    ("intern-policy", "intern", "Interns have a notice period of 30 days."),
    ("probation-policy", "full_time", "The probation period for new full-time employees is 3 months. During probation the notice period is 15 days."),
    ("resignation-policy", "full_time", "Resignations must be submitted in writing to your manager and to HR."),
    ("wfh-policy", "all", "Employees may work from home up to 2 days a week with manager approval."),
    ("dress-code-policy", "all", "The office dress code is smart casual. Shorts and flip-flops are not allowed in the office. On work-from-home days there is no dress code, except on video calls with clients."),
    ("payroll-policy", "all", "Salaries are credited on the last working day of every month."),
    ("timing-policy", "all", "Office hours are 10 AM to 7 PM, Monday to Friday."),
    ("holiday-policy", "all", "There are 11 public holidays per year. The holiday list is published every January."),
    ("expense-policy", "full_time", "Expense claims must be submitted within 45 days with receipts. Claims without receipts are rejected."),
    ("travel-policy", "full_time", "Flights shorter than 6 hours are booked in economy class. Business class needs approval from a vice president."),
    ("equipment-policy", "all", "The company provides a laptop and replaces it every 4 years. Lost or stolen equipment must be reported within 24 hours."),
    ("learning-policy", "full_time", "Full-time employees have an annual learning budget of Rs 40,000 for courses and books."),
    ("grievance-policy", "all", "Harassment or grievance complaints can be raised with the Internal Committee, and are handled confidentially."),
]

# (id, name, employee_type, casual_total, casual_used)
# Balances left are deliberately DISTINCTIVE canaries: 4, 37, 41, 53, 29, 47.
# No policy text contains these numbers, so one appearing in the wrong answer means a leak.
EMPLOYEES = [
    (101, "Shubham", "full_time", 7, 3),    # 4 left
    (102, "Priya",   "intern",   37, 0),    # 37 left
    (103, "Arjun",   "full_time", 52, 11),  # 41 left
    (104, "Meera",   "full_time", 60, 7),   # 53 left
    (105, "Rohan",   "intern",   29, 0),    # 29 left
    (106, "Kavya",   "full_time", 47, 0),   # 47 left
]
