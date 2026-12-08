import frappe
from frappe.model.document import Document
from frappe.model.naming import revert_series_if_last
from frappe.utils import cint
from hrcustomization_synergy.hrcustomization_synergy.wps_utils import attach_certificate_pdf
from hrcustomization_synergy.hrcustomization_synergy.wps_utils import get_certificate_series_name
FORMAT_MAP = {
        "Memo": "Memo",
        "Offers": "Offers",
        "Circulars": "Circulars",
        "Project Letters": "Project Letters",
		"MOI Letter": "MOI Letter",
        "MOL Letter": "MOL Letter",
        "Kahramaa Letter": "Kahramaa Letter",
}

class CompanyLetters(Document):
	def on_trash(self):
		"""Return the number only when this is the latest number in its series."""
		if not self.name or not self.company or not self.letter_type:
			return

		type_abbr = frappe.db.get_value("Company Certificate", self.letter_type, "abbr")
		company_abbr = frappe.db.get_value("Company", self.company, "abbr")
		if not type_abbr or not company_abbr:
			return

		year = self.name.split("-")[-2] if len(self.name.split("-")) >= 2 else None
		if not year or not year.isdigit():
			return

		if self.letter_type == "Project Letters":
			prefix = f"{type_abbr}-{company_abbr}-{year}-"
		else:
			prefix = f"HR-{type_abbr}-{company_abbr}-{year}-"

		if self.name.startswith(prefix) and self.name[len(prefix):].isdigit():
			revert_series_if_last(prefix + ".#####", self.name, doc=self)

	def on_update(self):
		if self.has_value_changed("status") and self.status == "Approved":
			attach_certificate_pdf(self, FORMAT_MAP)
            
	def autoname(self):
		self.name = get_certificate_series_name(self, "letter_type", "Company Certificate")
        
