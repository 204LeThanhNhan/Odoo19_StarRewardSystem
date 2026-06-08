from odoo import models, fields, api
from odoo.exceptions import ValidationError

class AllocateStarsWizard(models.TransientModel):
    _name = 'allocate.stars.wizard'
    _description = 'Wizard cấp sao hàng loạt (HR)'

    employee_ids = fields.Many2many('hr.employee', string='Nhân viên', required=True)
    stars = fields.Integer('Số sao cấp', required=True, default=10)
    reason = fields.Text('Lý do cấp sao')
    period_date = fields.Date('Tháng', required=True, default=fields.Date.today)

    @api.constrains('stars')
    def _check_stars(self):
        for wizard in self:
            if wizard.stars <= 0:
                raise ValidationError('Số sao phải lớn hơn 0!')

    def action_allocate_stars(self):
        """Cấp sao cho các nhân viên đã chọn"""
        self.ensure_one()
        
        period = self.period_date.replace(day=1)
        
        for employee in self.employee_ids:
            # Tìm hoặc tạo ví sao cho tháng này
            wallet = self.env['star.wallet'].search([
                ('employee_id', '=', employee.id),
                ('period_date', '=', period)
            ], limit=1)
            
            if not wallet:
                wallet = self.env['star.wallet'].create({
                    'employee_id': employee.id,
                    'period_date': period,
                    'allocated_stars': self.stars,
                })
            else:
                # Cộng thêm sao vào ví hiện tại
                wallet.allocated_stars += self.stars
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Thành công!',
                'message': f'Đã cấp {self.stars} sao cho {len(self.employee_ids)} nhân viên',
                'type': 'success',
                'sticky': False,
            }
        }
