from odoo import models, fields, api
from odoo.exceptions import ValidationError

class StarTransaction(models.Model):
    _name = 'star.transaction'
    _description = 'Giao dịch tặng sao'
    _order = 'create_date desc'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char('Mã giao dịch', required=True, copy=False, 
                       default='New', readonly=True)
    wallet_id = fields.Many2one('star.wallet', string='Ví sao', 
                                required=True, ondelete='cascade')
    sender_id = fields.Many2one('hr.employee', string='Người tặng', 
                               required=True, tracking=True)
    receiver_id = fields.Many2one('hr.employee', string='Người nhận', 
                                 required=True, tracking=True)
    stars = fields.Integer('Số sao', required=True, tracking=True)
    message = fields.Text('Lời nhắn', tracking=True)
    transaction_date = fields.Datetime('Ngày tặng', 
                                      default=fields.Datetime.now, readonly=True)
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('done', 'Hoàn thành'),
        ('cancelled', 'Đã hủy')
    ], string='Trạng thái', default='draft', tracking=True)

    @api.model
    def create(self, vals_list):
        if not isinstance(vals_list, list):
            vals_list = [vals_list]
        
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'star.transaction') or 'New'
        return super().create(vals_list)

    @api.constrains('sender_id', 'receiver_id')
    def _check_sender_receiver(self):
        for record in self:
            if record.sender_id == record.receiver_id:
                raise ValidationError('Không thể tự tặng sao cho chính mình!')

    @api.constrains('stars')
    def _check_stars_positive(self):
        for record in self:
            if record.stars <= 0:
                raise ValidationError('Số sao phải lớn hơn 0!')

    @api.constrains('wallet_id', 'sender_id', 'stars')
    def _check_available_stars(self):
        for record in self:
            if record.state == 'done' and record.wallet_id:
                if record.wallet_id.available_stars < 0:
                    raise ValidationError(
                        f'Không đủ sao! Bạn chỉ còn {record.wallet_id.available_stars + record.stars} sao.'
                    )

    def action_confirm(self):
        for record in self:
            if record.wallet_id.available_stars < record.stars:
                raise ValidationError(
                    f'Không đủ sao! Bạn chỉ còn {record.wallet_id.available_stars} sao.'
                )
            record.write({'state': 'done'})
            # Invalidate cache để cập nhật điểm thưởng của người nhận
            record.receiver_id.invalidate_recordset(['total_reward_points', 'available_reward_points'])

    def action_cancel(self):
        self.write({'state': 'cancelled'})
        # Invalidate cache khi hủy giao dịch
        for record in self:
            record.receiver_id.invalidate_recordset(['total_reward_points', 'available_reward_points'])
