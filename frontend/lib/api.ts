import axios, { AxiosInstance } from 'axios'

/**
 * Browser API client.
 *
 * All requests are same-origin and go through the authenticated reverse proxy
 * at `/api/backend/*`.  The proxy reads the Django token from the HttpOnly
 * NextAuth session cookie on the server, so the token is never exposed to
 * browser JavaScript and never written to localStorage.
 */
class ApiClient {
  private client: AxiosInstance

  constructor() {
    this.client = axios.create({
      baseURL: '/api/backend',
      headers: { 'Content-Type': 'application/json' },
      timeout: 30000,
      withCredentials: true,
    })

    this.client.interceptors.response.use(
      (response) => response,
      (error) => {
        if (
          error.response?.status === 401 &&
          typeof window !== 'undefined' &&
          !window.location.pathname.startsWith('/login')
        ) {
          window.location.href = '/login'
        }
        return Promise.reject(error)
      }
    )
  }

  async login(email: string, password: string) {
    const response = await this.client.post('/auth/login/', { email, password })
    return response.data
  }

  async logout() {
    const response = await this.client.post('/auth/logout/')
    return response.data
  }

  async getMe() {
    const response = await this.client.get('/auth/me/')
    return response.data
  }

  async changePassword(oldPassword: string, newPassword: string) {
    const response = await this.client.post('/auth/change-password/', {
      old_password: oldPassword,
      new_password: newPassword,
      new_password_confirm: newPassword,
    })
    return response.data
  }

  async getUnits() {
    const response = await this.client.get('/masters/units/')
    return response.data
  }

  async getProducts(params?: any) {
    const response = await this.client.get('/masters/products/', { params })
    return response.data
  }

  async getProductVariants(params?: any) {
    const response = await this.client.get('/masters/variants/', { params })
    return response.data
  }

  async getCustomers(params?: any) {
    const response = await this.client.get('/masters/customers/', { params })
    return response.data
  }

  async getSuppliers(params?: any) {
    const response = await this.client.get('/masters/suppliers/', { params })
    return response.data
  }

  async getRawMaterials(params?: any) {
    const response = await this.client.get('/masters/raw-materials/', { params })
    return response.data
  }

  async getPackagingMaterials(params?: any) {
    const response = await this.client.get('/masters/packaging-materials/', { params })
    return response.data
  }

  async getPriceLists(params?: any) {
    const response = await this.client.get('/masters/price-lists/', { params })
    return response.data
  }

  async getStockLocations() {
    const response = await this.client.get('/inventory/locations/')
    return response.data
  }

  async getInventoryItems(params?: any) {
    const response = await this.client.get('/inventory/items/', { params })
    return response.data
  }

  async getStockMovements(params?: any) {
    const response = await this.client.get('/inventory/movements/', { params })
    return response.data
  }

  async getStockLedger(params: any) {
    const response = await this.client.get('/inventory/movements/ledger/', { params })
    return response.data
  }

  async getStockBalance(params: any) {
    const response = await this.client.get('/inventory/movements/balance/', { params })
    return response.data
  }

  async getBOMs(params?: any) {
    const response = await this.client.get('/production/boms/', { params })
    return response.data
  }

  async getBOMRequirements(bomId: number, quantity: number) {
    const response = await this.client.get(`/production/boms/${bomId}/requirements/`, { params: { quantity } })
    return response.data
  }

  async checkBOMAvailability(bomId: number, quantity: number, locationId: number) {
    const response = await this.client.get(`/production/boms/${bomId}/check_availability/`, {
      params: { quantity, location: locationId },
    })
    return response.data
  }

  async getProductionRuns(params?: any) {
    const response = await this.client.get('/production/runs/', { params })
    return response.data
  }

  async createProductionRun(data: any) {
    const response = await this.client.post('/production/runs/', data)
    return response.data
  }

  async issueMaterials(runId: number, data: any) {
    const response = await this.client.post(`/production/runs/${runId}/issue_materials/`, data)
    return response.data
  }

  async recordOutput(runId: number, data: any) {
    const response = await this.client.post(`/production/runs/${runId}/record_output/`, data)
    return response.data
  }

  async calculateCost(runId: number) {
    const response = await this.client.post(`/production/runs/${runId}/calculate_cost/`)
    return response.data
  }

  async getVarianceReport(runId: number) {
    const response = await this.client.get(`/production/runs/${runId}/variance_report/`)
    return response.data
  }

  async getSalesOrders(params?: any) {
    const response = await this.client.get('/sales/orders/', { params })
    return response.data
  }

  async createSalesOrder(data: any) {
    const response = await this.client.post('/sales/orders/', data)
    return response.data
  }

  async submitOrder(orderId: number) {
    const response = await this.client.post(`/sales/orders/${orderId}/submit/`)
    return response.data
  }

  async approveOrder(orderId: number) {
    const response = await this.client.post(`/sales/orders/${orderId}/approve/`)
    return response.data
  }

  async rejectOrder(orderId: number, reason: string) {
    const response = await this.client.post(`/sales/orders/${orderId}/reject/`, { reason })
    return response.data
  }

  async generateInvoice(orderId: number) {
    const response = await this.client.post(`/sales/orders/${orderId}/generate_invoice/`)
    return response.data
  }

  async getInvoices(params?: any) {
    const response = await this.client.get('/sales/invoices/', { params })
    return response.data
  }

  async postInvoice(invoiceId: number) {
    const response = await this.client.post(`/sales/invoices/${invoiceId}/post/`)
    return response.data
  }

  async getDispatches(params?: any) {
    const response = await this.client.get('/sales/dispatches/', { params })
    return response.data
  }

  async getPurchaseOrders(params?: any) {
    const response = await this.client.get('/purchases/orders/', { params })
    return response.data
  }

  async createPurchaseOrder(data: any) {
    const response = await this.client.post('/purchases/orders/', data)
    return response.data
  }

  async getPurchaseReceipts(params?: any) {
    const response = await this.client.get('/purchases/receipts/', { params })
    return response.data
  }

  async createPurchaseReceipt(data: any) {
    const response = await this.client.post('/purchases/receipts/', data)
    return response.data
  }

  async postPurchaseReceipt(receiptId: number, locationId: number) {
    const response = await this.client.post(`/purchases/receipts/${receiptId}/post/`, { location: locationId })
    return response.data
  }

  async getPayments(params?: any) {
    const response = await this.client.get('/payments/payments/', { params })
    return response.data
  }

  async createPayment(data: any) {
    const response = await this.client.post('/payments/payments/', data)
    return response.data
  }

  async postPayment(paymentId: number) {
    const response = await this.client.post(`/payments/payments/${paymentId}/post/`)
    return response.data
  }

  async allocatePayment(paymentId: number, allocations: any[]) {
    const response = await this.client.post(`/payments/payments/${paymentId}/allocate/`, allocations)
    return response.data
  }

  async autoAllocatePayment(paymentId: number) {
    const response = await this.client.post(`/payments/payments/${paymentId}/auto_allocate/`)
    return response.data
  }

  async getReceivables(params?: any) {
    const response = await this.client.get('/payments/receivables/', { params })
    return response.data
  }

  async getAgeingReport() {
    const response = await this.client.get('/payments/receivables/ageing_report/')
    return response.data
  }

  async getExpenses(params?: any) {
    const response = await this.client.get('/payments/expenses/', { params })
    return response.data
  }

  async createExpense(data: any) {
    const response = await this.client.post('/payments/expenses/', data)
    return response.data
  }

  async getProductCostings(params?: any) {
    const response = await this.client.get('/costing/products/', { params })
    return response.data
  }

  async getRunCostings(params?: any) {
    const response = await this.client.get('/costing/runs/', { params })
    return response.data
  }

  async calculateRunCosting(runId: number) {
    const response = await this.client.post('/costing/runs/calculate/', { production_run: runId })
    return response.data
  }

  async generateReport(data: any) {
    const response = await this.client.post('/reports/generate/generate/', data, {
      responseType: data.export_format === 'CSV' || data.export_format === 'EXCEL' ? 'blob' : 'json',
    })
    return response
  }

  async getReportTypes() {
    const response = await this.client.get('/reports/generate/types/')
    return response.data
  }

  async getAuditLogs(params?: any) {
    const response = await this.client.get('/audit/logs/', { params })
    return response.data
  }

  async getBusinessEvents(params?: any) {
    const response = await this.client.get('/audit/events/', { params })
    return response.data
  }

  async getEventTimeline(params?: any) {
    const response = await this.client.get('/audit/events/timeline/', { params })
    return response.data
  }
}

export const api = new ApiClient()
