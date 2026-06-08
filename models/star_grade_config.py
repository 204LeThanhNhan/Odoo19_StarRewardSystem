from odoo import models, fields, api

class StarGradeConfig(models.Model):
    _name = 'star.grade.config'
    _description = 'Cấu hình số sao theo cấp bậc'
    _order = 'sequence, name'

    name = fields.Char('Tên cấp bậc', required=True)
    sequence = fields.Integer('Thứ tự', default=10)
    monthly_stars = fields.Integer('Số sao/tháng', required=True, default=10)
    job_ids = fields.Many2many('hr.job', string='Chức vụ áp dụng')
    active = fields.Boolean('Kích hoạt', default=True)
    description = fields.Text('Mô tả')

    _sql_constraints = [
        ('monthly_stars_positive', 'CHECK(monthly_stars > 0)', 
         'Số sao phải lớn hơn 0!')
    ]