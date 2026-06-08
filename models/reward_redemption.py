from odoo import models, fields, api
from odoo.exceptions import ValidationError

class RewardRedemption(models.Model):
    _name = 'reward.redemption'
    _description = 'Đổi thưởng'
    _order = 'create_date desc'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char('Mã đổi thưởng', required=True, copy=False, 
                       default='New', readonly=True)
    employee_id = fields.Many2one('hr.employee', string='Nhân viên', 
                                 required=True, tracking=True)
    reward_id = fields.Many2one('reward.catalog', string='Phần thưởng', 
                               required=True, tracking=True)
    required_stars = fields.Integer('Số sao cần', 
                                   related='reward_id.required_stars', readonly=True)
    reward_type = fields.Selection(related='reward_id.reward_type', readonly=True)
    cash_value = fields.Float(related='reward_id.cash_value', readonly=True)
    
    request_date = fields.Datetime('Ngày yêu cầu', 
                                  default=fields.Datetime.now, readonly=True)
    approval_date = fields.Datetime('Ngày duyệt', readonly=True, tracking=True)
    approved_by = fields.Many2one('res.users', string='Người duyệt', 
                                 readonly=True, tracking=True)
    
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('pending', 'Chờ duyệt'),
        ('approved', 'Đã duyệt'),
        ('rejected', 'Từ chối'),
        ('delivered', 'Đã giao')
    ], string='Trạng thái', default='draft', tracking=True)
    
    notes = fields.Text('Ghi chú')
    rejection_reason = fields.Text('Lý do từ chối', tracking=True)
    delivery_info = fields.Text('Thông tin giao hàng')

    @api.model
    def create(self, vals_list):
        if not isinstance(vals_list, list):
            vals_list = [vals_list]
        
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'reward.redemption') or 'New'
        
        return super().create(vals_list)

    @api.constrains('employee_id', 'reward_id', 'state')
    def _check_reward_points(self):
        for record in self:
            # Chỉ check khi gửi yêu cầu (pending) hoặc duyệt
            if record.state in ['pending', 'approved', 'delivered']:
                # Tính tổng điểm thưởng
                total_points = record.employee_id.total_reward_points
                
                # Tính điểm đã dùng (bao gồm cả pending, không tính record hiện tại)
                used_points = sum(
                    self.search([
                        ('employee_id', '=', record.employee_id.id),
                        ('state', 'in', ['pending', 'approved', 'delivered']),
                        ('id', '!=', record.id)
                    ]).mapped('required_stars')
                )
                
                available_points = total_points - used_points
                
                if available_points < record.required_stars:
                    raise ValidationError(
                        f'Không đủ điểm thưởng!\n'
                        f'Bạn có: {available_points} điểm\n'
                        f'Cần: {record.required_stars} điểm\n'
                        f'Thiếu: {record.required_stars - available_points} điểm'
                    )

    def action_submit(self):
        """Gửi yêu cầu đổi thưởng - trừ điểm và trừ stock ngay"""
        for record in self:
            # Check điểm trước khi gửi
            record._check_reward_points()
            
            # Check và trừ stock_qty nếu không phải unlimited
            if not record.reward_id.is_unlimited:
                if record.reward_id.stock_qty < 1:
                    raise ValidationError(f'Phần thưởng "{record.reward_id.name}" đã hết!')
                record.reward_id.stock_qty -= 1
            
            # Chuyển sang pending - điểm sẽ bị trừ ngay (vì compute tính cả pending)
            record.write({'state': 'pending'})
            # Invalidate cache để cập nhật available_reward_points
            record.employee_id.invalidate_recordset(['available_reward_points'])

    def action_approve(self):
        """HR duyệt đổi thưởng - stock đã trừ rồi khi submit"""
        for record in self:
            record.write({
                'state': 'approved',
                'approval_date': fields.Datetime.now(),
                'approved_by': self.env.user.id
            })

    def action_reject(self):
        """HR từ chối đổi thưởng - hoàn lại điểm và hoàn lại stock"""
        for record in self:
            # Hoàn lại stock_qty nếu không phải unlimited
            if not record.reward_id.is_unlimited:
                record.reward_id.stock_qty += 1
            
            record.write({'state': 'rejected'})
            # Invalidate cache để cập nhật available_reward_points (điểm được hoàn lại)
            record.employee_id.invalidate_recordset(['available_reward_points'])

    def action_deliver(self):
        """Đánh dấu đã giao thưởng"""
        self.write({'state': 'delivered'})