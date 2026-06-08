from odoo import models, fields, api
from odoo.exceptions import ValidationError

class GiveStarsWizard(models.TransientModel):
    _name = 'give.stars.wizard'
    _description = 'Wizard tặng sao'

    sender_id = fields.Many2one('hr.employee', string='Người tặng', 
                               default=lambda self: self.env.user.employee_id,
                               readonly=True)
    receiver_id = fields.Many2one('hr.employee', string='Tặng cho', 
                                 required=True, 
                                 domain="[('id', '!=', sender_id)]")
    stars = fields.Integer('Số sao', required=True, default=1)
    message = fields.Text('Lời nhắn')
    
    available_stars = fields.Integer('Sao còn lại', 
                                    compute='_compute_available_stars')
    wallet_id = fields.Many2one('star.wallet', compute='_compute_wallet', 
                               store=False)

    @api.depends('sender_id')
    def _compute_wallet(self):
        for wizard in self:
            if wizard.sender_id:
                period = fields.Date.today().replace(day=1)
                wallet = self.env['star.wallet'].search([
                    ('employee_id', '=', wizard.sender_id.id),
                    ('period_date', '=', period)
                ], limit=1)
                
                if not wallet:
                    stars = self.env['star.wallet']._get_employee_monthly_stars(
                        wizard.sender_id)
                    wallet = self.env['star.wallet'].create({
                        'employee_id': wizard.sender_id.id,
                        'period_date': period,
                        'allocated_stars': stars,
                    })
                
                wizard.wallet_id = wallet
            else:
                wizard.wallet_id = False

    @api.depends('wallet_id')
    def _compute_available_stars(self):
        for wizard in self:
            wizard.available_stars = wizard.wallet_id.available_stars if wizard.wallet_id else 0

    @api.constrains('stars')
    def _check_stars(self):
        for wizard in self:
            if wizard.stars <= 0:
                raise ValidationError('Số sao phải lớn hơn 0!')
            
            if wizard.stars > wizard.available_stars:
                raise ValidationError(
                    f'Không đủ sao! Bạn chỉ còn {wizard.available_stars} sao.'
                )

    @api.constrains('sender_id', 'receiver_id')
    def _check_sender_receiver(self):
        for wizard in self:
            if wizard.sender_id == wizard.receiver_id:
                raise ValidationError('Không thể tự tặng sao cho chính mình!')

    def action_give_stars(self):
        """Thực hiện tặng sao"""
        self.ensure_one()
        
        if not self.wallet_id:
            raise ValidationError('Không tìm thấy ví sao!')
        
        transaction = self.env['star.transaction'].create({
            'wallet_id': self.wallet_id.id,
            'sender_id': self.sender_id.id,
            'receiver_id': self.receiver_id.id,
            'stars': self.stars,
            'message': self.message,
            'state': 'done'
        })
        
        # Invalidate cache để cập nhật điểm thưởng của người nhận
        self.receiver_id.invalidate_recordset(['total_reward_points', 'available_reward_points'])
        # Invalidate cache của ví người tặng
        self.wallet_id.invalidate_recordset(['used_stars', 'available_stars'])
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Thành công!',
                'message': f'Đã tặng {self.stars} sao cho {self.receiver_id.name}',
                'type': 'success',
                'sticky': False,
            }
        }