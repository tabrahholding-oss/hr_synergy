import frappe
from frappe.utils import flt
from frappe.model.document import Document

class OvertimeArrears(Document):
    def before_submit(self):
        # Validation check
        if not self.overtime_records:
            frappe.throw("No overtime records found.")

        employee_ot_map = {}
        employee_salaries = {}

        # Recalculate each row on the server so submitted arrears always use
        # the same salary base and overtime multipliers as the form.
        for row in self.overtime_records:
            if not row.employee:
                continue

            if row.employee not in employee_salaries:
                assignments = frappe.get_all(
                    "Salary Structure Assignment",
                    filters={"employee": row.employee, "docstatus": 1},
                    fields=["custom_total_salary"],
                    order_by="from_date desc",
                    limit=1,
                )
                employee_salaries[row.employee] = (
                    flt(assignments[0].custom_total_salary) if assignments else 0
                )

            hourly_salary = employee_salaries[row.employee] / 30 / 8
            row.total_ot_salary = flt(
                hourly_salary * 1.25 * flt(row.normal_ot_hours)
                + hourly_salary * 1.5 * flt(row.holiday_ot_hours)
                + hourly_salary * 2 * flt(row.special_ot_hours),
                2,
            )

            if not row.total_ot_salary:
                continue

            current_total = employee_ot_map.get(row.employee) or 0
            employee_ot_map[row.employee] = current_total + row.total_ot_salary

        # Create Additional Salary per employee
        for employee, total_amount in employee_ot_map.items():
            if not total_amount or total_amount <= 0:
                continue

            # Prevent duplicate Additional Salary on re-submit
            existing = frappe.get_all(
                "Additional Salary",
                filters={
                    "employee": employee,
                    "ref_doctype": "Overtime Arrears",
                    "ref_docname": self.name,
                    "docstatus": 1
                },
                limit=1
            )

            if existing:
                continue

            additional_salary = frappe.get_doc({
                "doctype": "Additional Salary",
                "employee": employee,
                "salary_component": "Additional Salary",
                "amount": total_amount,
                "payroll_date": self.payroll_date or self.to_date,
                "ref_doctype": "Overtime Arrears",
                "ref_docname": self.name
            })

            additional_salary.insert(ignore_permissions=True)
            additional_salary.submit()
