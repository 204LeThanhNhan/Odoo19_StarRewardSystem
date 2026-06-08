from odoo import models, fields, api
from odoo.exceptions import ValidationError

class StarWallet(models.Model):
    _name = 'star.wallet'
    _description = 'Ví sao của nhân viên theo tháng'
    _order = 'period_date desc, employee_id'

    employee_id = fields.Many2one('hr.employee', string='Nhân viên', 
                                  required=True, ondelete='cascade')
    period_date = fields.Date('Tháng', required=True, 
                             default=fields.Date.today)
    allocated_stars = fields.Integer('Sao được cấp', default=0, readonly=True)
    used_stars = fields.Integer('Sao đã tặng', compute='_compute_stars', 
                               store=True)
    available_stars = fields.Integer('Sao còn lại', compute='_compute_stars', 
                                    store=True)
    reward_points = fields.Integer('Điểm thưởng', 
                                  compute='_compute_reward_points', store=False)
    transaction_ids = fields.One2many('star.transaction', 'wallet_id', 
                                     string='Giao dịch tặng đi')
    all_transaction_ids = fields.Many2many('star.transaction', 
                                          compute='_compute_all_transactions',
                                          string='Tất cả giao dịch trong tháng')
    all_transaction_count = fields.Integer('Số giao dịch', 
                                          compute='_compute_all_transactions')

    _sql_constraints = [
        ('unique_employee_period', 'UNIQUE(employee_id, period_date)', 
         'Mỗi nhân viên chỉ có 1 ví sao trong 1 tháng!')
    ]

    @api.depends('transaction_ids', 'transaction_ids.stars', 'transaction_ids.state', 'allocated_stars')
    def _compute_stars(self):
        for wallet in self:
            given_out = sum(wallet.transaction_ids.filtered(
                lambda t: t.sender_id == wallet.employee_id and t.state == 'done'
            ).mapped('stars'))
            wallet.used_stars = given_out
            wallet.available_stars = wallet.allocated_stars - given_out

    @api.depends('employee_id')
    def _compute_reward_points(self):
        """Tính tổng sao nhận được từ TẤT CẢ giao dịch (không chỉ trong ví này)"""
        for wallet in self:
            # Tìm tất cả giao dịch mà employee này là người nhận
            all_received_transactions = self.env['star.transaction'].search([
                ('receiver_id', '=', wallet.employee_id.id),
                ('state', '=', 'done')
            ])
            received = sum(all_received_transactions.mapped('stars'))
            wallet.reward_points = received

    @api.depends('employee_id', 'period_date')
    def _compute_all_transactions(self):
        """Lấy tất cả giao dịch (tặng + nhận) trong tháng này"""
        for wallet in self:
            if not wallet.employee_id or not wallet.period_date:
                wallet.all_transaction_ids = False
                wallet.all_transaction_count = 0
                continue
            
            # Tính ngày đầu và cuối tháng
            from datetime import datetime, timedelta
            period_start = wallet.period_date
            if wallet.period_date.month == 12:
                period_end = wallet.period_date.replace(year=wallet.period_date.year + 1, month=1, day=1)
            else:
                period_end = wallet.period_date.replace(month=wallet.period_date.month + 1, day=1)
            
            # Chuyển date thành datetime để so sánh
            period_start_dt = datetime.combine(period_start, datetime.min.time())
            period_end_dt = datetime.combine(period_end, datetime.min.time())
            
            # Tìm tất cả giao dịch trong tháng (cả tặng và nhận)
            transactions = self.env['star.transaction'].search([
                '|',
                ('sender_id', '=', wallet.employee_id.id),
                ('receiver_id', '=', wallet.employee_id.id),
                ('transaction_date', '>=', period_start_dt),
                ('transaction_date', '<', period_end_dt),
            ], order='transaction_date desc')
            
            wallet.all_transaction_ids = transactions
            wallet.all_transaction_count = len(transactions)

    @api.model
    def allocate_monthly_stars(self):
        """Cron job: Cấp sao hàng tháng cho tất cả nhân viên"""
        today = fields.Date.today()
        period = today.replace(day=1)
        
        employees = self.env['hr.employee'].search([('active', '=', True)])
        
        for emp in employees:
            existing = self.search([
                ('employee_id', '=', emp.id),
                ('period_date', '=', period)
            ])
            
            if existing:
                continue
            
            stars = self._get_employee_monthly_stars(emp)
            
            self.create({
                'employee_id': emp.id,
                'period_date': period,
                'allocated_stars': stars,
            })

    def _get_employee_monthly_stars(self, employee):
        """Tính số sao được cấp - Mặc định 50 sao/tháng cho tất cả nhân viên"""
        # Nếu muốn cấp theo cấp bậc, uncomment đoạn code dưới:
        # if employee.job_id:
        #     config = self.env['star.grade.config'].search([
        #         ('job_ids', 'in', employee.job_id.id),
        #         ('active', '=', True)
        #     ], limit=1)
        #     if config:
        #         return config.monthly_stars
        
        # Cấp cố định 50 sao/tháng cho tất cả nhân viên
        return 50

    def action_view_all_transactions(self):
        """Button test: Xem tất cả giao dịch"""
        self.ensure_one()
        
        from datetime import datetime
        period_start = self.period_date
        if self.period_date.month == 12:
            period_end = self.period_date.replace(year=self.period_date.year + 1, month=1, day=1)
        else:
            period_end = self.period_date.replace(month=self.period_date.month + 1, day=1)
        
        period_start_dt = datetime.combine(period_start, datetime.min.time())
        period_end_dt = datetime.combine(period_end, datetime.min.time())
        
        return {
            'name': f'Giao dịch của {self.employee_id.name} - Tháng {self.period_date}',
            'type': 'ir.actions.act_window',
            'res_model': 'star.transaction',
            'view_mode': 'list,form',
            'domain': [
                '|',
                ('sender_id', '=', self.employee_id.id),
                ('receiver_id', '=', self.employee_id.id),
                ('transaction_date', '>=', period_start_dt),
                ('transaction_date', '<', period_end_dt),
            ],
            'context': {'default_sender_id': self.employee_id.id}
        }
