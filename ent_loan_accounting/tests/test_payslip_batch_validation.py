# -*- coding: utf-8 -*-
"""Non-regression guard: validating a payroll batch of several payslips.

The loan accounting hook iterated ``self.input_line_ids`` on the whole
recordset and read ``self.date_from`` on it.  Validating two payslips at once
therefore raised ``ValueError: Expected singleton: hr.payslip(...)``.
"""

from datetime import date

from odoo import Command
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged('post_install', '-at_install')
class TestLoanPayslipBatchValidation(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.structure = (
            cls.env.ref(
                'l10n_cd_hr_payroll.hr_payroll_salary_struct_national_employee',
                raise_if_not_found=False,
            )
            or cls.env['hr.payroll.structure'].search([], limit=1)
        )
        if not cls.structure:
            structure_type = cls.env['hr.payroll.structure.type'].create({
                'name': 'Loan Batch Test Structure Type',
            })
            cls.structure = cls.env['hr.payroll.structure'].create({
                'name': 'Loan Batch Test Structure',
                'type_id': structure_type.id,
            })
        cls.input_type = cls.env['hr.payslip.input.type'].search(
            [('code', '=', 'LO')], limit=1)
        if not cls.input_type:
            cls.input_type = cls.env['hr.payslip.input.type'].create({
                'name': 'Loan',
                'code': 'LO',
            })
        cls.payslips = cls.env['hr.payslip']
        for index in range(2):
            employee = cls.env['hr.employee'].create({
                'name': 'Loan Batch Employee %s' % index,
                'company_id': cls.company.id,
            })
            contract = cls.env['hr.contract'].create({
                'name': 'Loan Batch Contract %s' % index,
                'employee_id': employee.id,
                'wage': 100000.0,
                'state': 'open',
                'date_start': date(2024, 1, 1),
                'company_id': cls.company.id,
            })
            cls.payslips |= cls.env['hr.payslip'].create({
                'name': 'Loan Batch Payslip %s' % index,
                'employee_id': employee.id,
                'contract_id': contract.id,
                'company_id': cls.company.id,
                'struct_id': cls.structure.id,
                'date_from': date(2025, 1, 1),
                'date_to': date(2025, 1, 31),
                'input_line_ids': [
                    Command.create({
                        'input_type_id': cls.input_type.id,
                        'amount': 100.0,
                        'name': 'Loan',
                    }),
                ],
            })

    def test_action_payslip_done_accepts_multiple_payslips_with_inputs(self):
        self.assertEqual(len(self.payslips), 2)
        self.assertTrue(all(self.payslips.mapped('input_line_ids')))
        self.payslips.action_payslip_done()
        self.assertEqual(set(self.payslips.mapped('state')), {'done'})
