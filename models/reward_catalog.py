from odoo import models, fields, api

class RewardCatalog(models.Model):
    _name = 'reward.catalog'
    _description = 'Danh mục quà thưởng'
    _order = 'sequence, name'
    _rec_name = 'name'

    name = fields.Char('Tên phần thưởng', required=True)
    sequence = fields.Integer('Thứ tự', default=10)
    reward_type = fields.Selection([
        ('cash', 'Tiền mặt'),
        ('gift', 'Quà tặng'),
        ('voucher', 'Phiếu mua hàng'),
        ('other', 'Khác')
    ], string='Loại thưởng', required=True, default='gift')
    
    required_stars = fields.Integer('Số sao yêu cầu', required=True)
    cash_value = fields.Float('Giá trị tiền (VNĐ)')
    description = fields.Html('Mô tả')
    image = fields.Binary('Hình ảnh')
    
    stock_qty = fields.Integer('Số lượng tồn', default=1)
    is_unlimited = fields.Boolean('Không giới hạn', default=False)
    available = fields.Boolean('Còn hàng', compute='_compute_available', 
                              store=True)
    
    active = fields.Boolean('Kích hoạt', default=True)
    redemption_count = fields.Integer('Số lần đổi', 
                                     compute='_compute_redemption_count')

    _sql_constraints = [
        ('required_stars_positive', 'CHECK(required_stars > 0)', 
         'Số sao yêu cầu phải lớn hơn 0!')
    ]

    @api.depends('stock_qty', 'is_unlimited')
    def _compute_available(self):
        for record in self:
            record.available = record.is_unlimited or record.stock_qty > 0

    def _compute_redemption_count(self):
        for record in self:
            record.redemption_count = self.env['reward.redemption'].search_count([
                ('reward_id', '=', record.id),
                ('state', '=', 'approved')
            ])
    
    @api.onchange('is_unlimited')
    def _onchange_is_unlimited(self):
        """Khi check unlimited, set stock_qty = 0"""
        if self.is_unlimited:
            self.stock_qty = 0
            
            
    def action_create_redemption(self):
        """Mở wizard để tạo đơn đổi thưởng"""
        self.ensure_one()
        return {
            'name': 'Đổi thưởng',
            'type': 'ir.actions.act_window',
            'res_model': 'reward.redemption',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_reward_id': self.id,
                'default_employee_id': self.env.user.employee_id.id,
            }
        }
