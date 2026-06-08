{
    'name': 'Star Reward System',
    'version': '1.0.0',
    'category': 'Human Resources',
    'summary': 'Hệ thống tặng sao và đổi thưởng cho nhân viên - Tăng động lực và ghi nhận đóng góp',
    'description': """
        Star Reward System - Hệ thống quản lý tặng sao và đổi thưởng
        ==============================================================
        
        Tính năng chính:
        ----------------
        * ⭐ Tặng sao cho đồng nghiệp để ghi nhận đóng góp
        * 🎁 Đổi điểm thưởng lấy quà hoặc tiền mặt
        * 💰 Cấp sao tự động hàng tháng theo cấp bậc
        * 📊 Theo dõi lịch sử giao dịch chi tiết
        * ✅ HR duyệt yêu cầu đổi thưởng
        * 🔧 Cấp sao bổ sung linh hoạt
        
        Quy tắc nghiệp vụ:
        ------------------
        * Sao của bản thân không tự đổi - chỉ đổi bằng sao nhận được
        * Điểm thưởng tích lũy không giới hạn thời gian
        * Trừ điểm và stock ngay khi gửi yêu cầu
        * Hoàn lại nếu HR từ chối
        
        Dành cho:
        ---------
        * Doanh nghiệp muốn xây dựng văn hóa ghi nhận
        * Tăng cường động lực làm việc
        * Khuyến khích tinh thần đồng đội
        
        Phiên bản: Odoo 19.0+
        Tác giả: SR0323 - ThanhNhan - SaiGon Trade
    """,
    'author': 'SR0323 - ThanhNhan - SaiGon Trade',
    'license': 'LGPL-3',
    'depends': ['hr', 'mail'],
    'data': [
        'security/reward_catalog_security.xml',
        'security/ir.model.access.csv',
        'data/star_allocation_cron.xml',
        'views/menu_views.xml',
        'views/star_grade_config_views.xml',
        'views/star_wallet_views.xml',
        'views/star_transaction_views.xml',
        'views/reward_catalog_views.xml',
        'views/reward_redemption_views.xml',
        'views/hr_employee_views.xml',
        'views/give_stars_wizard_views.xml',
        'views/allocate_stars_wizard_views.xml',
    ],
    'images': ['static/description/icon.png'],
    'installable': True,
    'application': True,
    'auto_install': False,
    'price': 0.00,
    'currency': 'USD',
}
