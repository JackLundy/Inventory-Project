import requests
import os
from dotenv import load_dotenv
load_dotenv()
from .models import TimesheetEntry


SORTMYBOOKS_URL = "https://sortmybooksonline.com/api/json"
SORTMYBOOKS_HASH = os.environ.get('SORTMYBOOKS_HASH')
SORTMYBOOKS_SYSTEM_ID = os.environ.get('SORTMYBOOKS_SYSTEM_ID')

def smb_request(endpoint, data):
    """Base function for all SortMyBooks API calls"""
    url = f"{SORTMYBOOKS_URL}/{endpoint}"
    payload = {
        'hash': SORTMYBOOKS_HASH,
        'system_id': SORTMYBOOKS_SYSTEM_ID,
        **data
    }
    response = requests.post(url, data=payload)
    try:
        return response.json()
    except:
        return {'error': response.text}

def get_jobs():
    """Get all jobs from SortMyBooks"""
    return smb_request('job/list', {})

def get_nominals():
    """Get all nominal account codes"""
    return smb_request('nominal/list', {})

def push_payroll_entry(employee_name, hours, hourly_rate, week_ending, nominal_id):
    """
    Push a single employee's weekly hours as a purchase entry
    """
    total = round(float(hours) * float(hourly_rate), 2)

    # Step 1 — Create the purchase header
    purchase = smb_request('purchase/add', {
        'ref_no': f'Payroll - {employee_name} - {week_ending}',
        'doc_date': str(week_ending),
        'nominal_id': nominal_id,
    })

    if 'response' not in purchase:
        return {'error': f'Failed to create purchase: {purchase}'}

    dochead_id = purchase['response']

    # Step 2 — Add the line item
    line = smb_request('purchasespec/add', {
        'dochead_id': dochead_id,
        'total_net': total,
        'total_gross': total,
        'total_vat': 0,
        'nominal_id': nominal_id,
    })

    return {
        'employee': employee_name,
        'hours': hours,
        'total_pay': total,
        'sortmybooks_id': dochead_id,
        'status': 'pushed'
    }

def push_weekly_payroll(week_start, week_end, hourly_rates, nominal_id):
    """
    Push entire week's payroll to SortMyBooks
    hourly_rates = {'John Murphy': 18.00, 'Dave Kelly': 16.00}
    """
    entries = TimesheetEntry.objects.filter(
        date__range=[week_start, week_end]
    )

    # Group hours by employee
    employee_hours = {}
    for entry in entries:
        name = entry.employee.get_full_name() or entry.employee.username
        if name not in employee_hours:
            employee_hours[name] = 0
        employee_hours[name] += float(entry.hours_worked)

    # Push each employee to SortMyBooks
    results = []
    for employee, hours in employee_hours.items():
        rate = hourly_rates.get(employee, 0)
        if rate > 0:
            result = push_payroll_entry(
                employee_name=employee,
                hours=hours,
                hourly_rate=rate,
                week_ending=week_end,
                nominal_id=nominal_id
            )
            results.append(result)

    return results