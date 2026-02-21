from core.models import Company, Staff, InventoryTransfer


def company_context(request):
    """自動注入 company_code 到所有模板 context 中，
    確保導航列（base.html）在任何頁面都能正確顯示。
    """
    if not request.user.is_authenticated:
        return {}
    
    company_code = None
    
    # 1. 嘗試從 URL 路徑中提取 company_code
    path_parts = request.path.strip('/').split('/')
    if path_parts and path_parts[0]:
        candidate = path_parts[0]
        if Company.objects.filter(code=candidate).exists():
            company_code = candidate
    
    # 2. 如果 URL 中沒有，嘗試從使用者的 Staff 記錄取得
    if not company_code:
        try:
            staff = Staff.objects.select_related('branch__company', 'company').get(user=request.user)
            if staff.company:
                company_code = staff.company.code
            elif staff.branch and staff.branch.company:
                company_code = staff.branch.company.code
        except Staff.DoesNotExist:
            pass
    
    
    # 4. 計算待處理調撥單數量 (通知功能)
    pending_transfer_count = 0
    try:
        staff = Staff.objects.select_related('branch__company', 'company').get(user=request.user)
        # 根據角色不同，關注點不同
        if request.user.is_superuser or staff.role in [Staff.ROLE_COMPANY_OWNER, Staff.ROLE_COMPANY_ADMIN]:
            # 總部管：
            # 1. 待審核 (第一關)
            to_approve = InventoryTransfer.objects.filter(
                item__company__code=company_code if company_code else staff.company.code,
                status='pending'
            ).count()
            # 2. 待出貨 (如果總部是發貨方)
            to_ship_hq = InventoryTransfer.objects.filter(from_branch__isnull=True, status='confirmed').count()
            # 3. 待收貨 (如果總部是收貨方)
            to_receive_hq = InventoryTransfer.objects.filter(to_branch__isnull=True, status='shipped').count()
            pending_transfer_count = to_approve + to_ship_hq + to_receive_hq
        elif staff.role == Staff.ROLE_BRANCH_ADMIN:
            # 分店管：
            # 1. 待確認接單 (第二關) - 身為出貨方
            to_confirm = InventoryTransfer.objects.filter(from_branch=staff.branch, status='approved').count()
            # 2. 待出貨 (第三關) - 身為出貨方
            to_ship = InventoryTransfer.objects.filter(from_branch=staff.branch, status='confirmed').count()
            # 3. 待收貨 (第四關) - 身為收貨方
            to_receive = InventoryTransfer.objects.filter(to_branch=staff.branch, status='shipped').count()
            pending_transfer_count = to_confirm + to_ship + to_receive
    except Exception:
        pass
        
    context = {'company_code': company_code} if company_code else {}
    if pending_transfer_count > 0:
        context['pending_transfer_count'] = pending_transfer_count
    return context
