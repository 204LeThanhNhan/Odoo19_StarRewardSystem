from odoo import models, fields, api
from odoo.exceptions import ValidationError

class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    star_wallet_ids = fields.One2many('star.wallet', 'employee_id', 
                                     string='Ví sao')
    current_wallet_id = fields.Many2one('star.wallet', 
                                       compute='_compute_current_wallet', 
                                       string='Ví tháng này')
    total_reward_points = fields.Integer('Tổng điểm thưởng', 
                                        compute='_compute_reward_points')
    available_reward_points = fields.Integer('Điểm còn lại', 
                                            compute='_compute_reward_points')
    
    # Lịch sử giao dịch
    sent_transaction_ids = fields.One2many('star.transaction', 'sender_id',
                                          string='Lịch sử tặng sao')
    received_transaction_ids = fields.One2many('star.transaction', 'receiver_id',
                                              string='Lịch sử nhận sao')
    
    # Lịch sử đổi thưởng
    redemption_ids = fields.One2many('reward.redemption', 'employee_id',
                                    string='Lịch sử đổi thưởng')
    
    # Check xem có phải HR không (dựa vào department)
    is_hr_department = fields.Boolean('Thuộc phòng HR', 
                                     compute='_compute_is_hr_department',
                                     store=False)
    
    # Tất cả yêu cầu đổi thưởng chờ duyệt (cho HR xem)
    all_pending_redemption_ids = fields.Many2many('reward.redemption',
                                                 compute='_compute_all_pending_redemptions',
                                                 string='Tất cả yêu cầu chờ duyệt')
    
    # Tất cả yêu cầu đổi thưởng (cho HR xem lịch sử)
    all_redemption_ids = fields.Many2many('reward.redemption',
                                         'hr_employee_all_redemption_rel',
                                         'employee_id', 'redemption_id',
                                         compute='_compute_all_redemptions',
                                         string='Tất cả yêu cầu đổi thưởng')
    
    # Fields cho tab "Cấp sao bổ sung"
    employee_ids_for_allocation = fields.Many2many('hr.employee',
                                                   'hr_employee_allocation_rel',
                                                   'from_employee_id', 'to_employee_id',
                                                   string='Nhân viên cần cấp sao')
    stars_to_allocate = fields.Integer('Số sao cấp', default=10)
    allocation_period = fields.Date('Tháng cấp sao', default=fields.Date.today)
    allocation_reason = fields.Text('Lý do cấp sao')
    
    @api.depends('star_wallet_ids')
    def _compute_current_wallet(self):
        for emp in self:
            period = fields.Date.today().replace(day=1)
            wallet = self.env['star.wallet'].search([
                ('employee_id', '=', emp.id),
                ('period_date', '=', period)
            ], limit=1)
            emp.current_wallet_id = wallet
    
    @api.depends('department_id')
    def _compute_is_hr_department(self):
        """Check xem employee có thuộc department HR không"""
        for emp in self:
            # Tìm department có tên là "HR" (không phân biệt hoa thường)
            if emp.department_id:
                emp.is_hr_department = emp.department_id.name.upper() == 'HR'
            else:
                emp.is_hr_department = False
    
    def _compute_all_pending_redemptions(self):
        """Lấy tất cả yêu cầu đổi thưởng chờ duyệt (cho HR)"""
        for emp in self:
            if emp.is_hr_department:
                # Lấy tất cả yêu cầu chờ duyệt
                redemptions = self.env['reward.redemption'].search([
                    ('state', '=', 'pending')
                ], order='request_date desc')
                emp.all_pending_redemption_ids = redemptions
            else:
                emp.all_pending_redemption_ids = False
    
    def _compute_all_redemptions(self):
        """Lấy tất cả yêu cầu đổi thưởng (cho HR xem lịch sử)"""
        for emp in self:
            if emp.is_hr_department:
                # Lấy tất cả yêu cầu
                redemptions = self.env['reward.redemption'].search([],
                    order='request_date desc')
                emp.all_redemption_ids = redemptions
            else:
                emp.all_redemption_ids = False

    def _compute_reward_points(self):
        """Tính tổng điểm thưởng từ tất cả giao dịch nhận được"""
        for emp in self:
            # Tổng sao nhận được từ người khác
            all_received = self.env['star.transaction'].search([
                ('receiver_id', '=', emp.id),
                ('state', '=', 'done')
            ])
            total = sum(all_received.mapped('stars'))
            
            # Số sao đã đổi thưởng (bao gồm cả pending - đang chờ duyệt)
            used = sum(self.env['reward.redemption'].search([
                ('employee_id', '=', emp.id),
                ('state', 'in', ['pending', 'approved', 'delivered'])
            ]).mapped('required_stars'))
            
            emp.total_reward_points = total
            emp.available_reward_points = total - used

    def action_give_stars(self):
        """Button để mở wizard tặng sao"""
        return {
            'type': 'ir.actions.act_window',
            'name': 'Tặng sao',
            'res_model': 'give.stars.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_sender_id': self.id}
        }
        
    def action_view_my_wallets(self):
        """Xem ví sao của nhân viên"""
        self.ensure_one()
        return {
            'name': 'Ví sao của tôi',
            'type': 'ir.actions.act_window',
            'res_model': 'star.wallet',
            'view_mode': 'list,form',
            'domain': [('employee_id', '=', self.id)],
            'context': {'default_employee_id': self.id}
        }
        
    def action_redeem_reward(self):
        """Mở form tạo yêu cầu đổi thưởng"""
        self.ensure_one()
        
        return {
            'name': f'Đổi quà thưởng - {self.name}',
            'type': 'ir.actions.act_window',
            'res_model': 'reward.redemption',
            'view_mode': 'form',
            'view_id': self.env.ref('star_reward.view_reward_redemption_form_popup').id,
            'target': 'new',
            'context': {
                'default_employee_id': self.id,
                'hide_chatter': True,
                'form_view_initial_mode': 'edit',
            },
        }
    
    def action_view_reward_catalog(self):
        """Xem danh mục quà thưởng"""
        return {
            'name': 'Danh mục quà thưởng',
            'type': 'ir.actions.act_window',
            'res_model': 'reward.catalog',
            'view_mode': 'list,form',
            'domain': [('active', '=', True), ('available', '=', True)],
            'target': 'current',
        }
    
    def action_view_pending_redemptions(self):
        """Xem yêu cầu đổi thưởng chờ duyệt của nhân viên này"""
        self.ensure_one()
        return {
            'name': f'Yêu cầu đổi thưởng chờ duyệt - {self.name}',
            'type': 'ir.actions.act_window',
            'res_model': 'reward.redemption',
            'view_mode': 'list,form',
            'domain': [('employee_id', '=', self.id), ('state', '=', 'pending')],
            'target': 'current',
        }
    
    def action_view_all_pending_redemptions(self):
        """Xem TẤT CẢ yêu cầu đổi thưởng chờ duyệt (cho HR)"""
        return {
            'name': 'Tất cả yêu cầu đổi thưởng chờ duyệt',
            'type': 'ir.actions.act_window',
            'res_model': 'reward.redemption',
            'view_mode': 'list,form',
            'domain': [('state', '=', 'pending')],
            'target': 'current',
        }
    
    def action_allocate_stars_inline(self):
        """Cấp sao trực tiếp từ tab (không dùng wizard)"""
        self.ensure_one()
        
        if not self.employee_ids_for_allocation:
            raise ValidationError('Vui lòng chọn ít nhất 1 nhân viên!')
        
        if self.stars_to_allocate <= 0:
            raise ValidationError('Số sao phải lớn hơn 0!')
        
        period = self.allocation_period.replace(day=1)
        
        for employee in self.employee_ids_for_allocation:
            # Tìm hoặc tạo ví sao cho tháng này
            wallet = self.env['star.wallet'].search([
                ('employee_id', '=', employee.id),
                ('period_date', '=', period)
            ], limit=1)
            
            if not wallet:
                wallet = self.env['star.wallet'].create({
                    'employee_id': employee.id,
                    'period_date': period,
                    'allocated_stars': self.stars_to_allocate,
                })
            else:
                # Cộng thêm sao vào ví hiện tại
                wallet.allocated_stars += self.stars_to_allocate
        
        # Reset fields sau khi cấp xong
        self.write({
            'employee_ids_for_allocation': [(5, 0, 0)],  # Clear all
            'stars_to_allocate': 10,
            'allocation_reason': False,
        })
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Thành công!',
                'message': f'Đã cấp {self.stars_to_allocate} sao cho {len(self.employee_ids_for_allocation)} nhân viên',
                'type': 'success',
                'sticky': False,
            }
        }
