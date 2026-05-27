/**
 * API Service - Gọi backend FastAPI
 */
const API_BASE = '/api';

class ApiService {
  constructor() {
    this.token = localStorage.getItem('token');
  }

  getHeaders() {
    const headers = { 'Content-Type': 'application/json' };
    if (this.token) {
      headers['Authorization'] = `Bearer ${this.token}`;
    }
    return headers;
  }

  setToken(token) {
    this.token = token;
    localStorage.setItem('token', token);
  }

  clearToken() {
    this.token = null;
    localStorage.removeItem('token');
    localStorage.removeItem('user');
  }

  async request(method, path, body = null) {
    const options = {
      method,
      headers: this.getHeaders(),
    };
    if (body) options.body = JSON.stringify(body);

    const response = await fetch(`${API_BASE}${path}`, options);

    if (response.status === 401) {
      this.clearToken();
      window.location.reload();
      throw new Error('Phiên đăng nhập hết hạn');
    }

    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || 'Có lỗi xảy ra');
    }
    return data;
  }

  // Auth
  async login(username, password) {
    const data = await this.request('POST', '/auth/login', { username, password });
    this.setToken(data.access_token);
    localStorage.setItem('user', JSON.stringify(data.user));
    return data;
  }

  async register(userData) {
    return this.request('POST', '/auth/register', userData);
  }

  // Drugs
  async getDrugs(search = '') {
    const query = search ? `?search=${encodeURIComponent(search)}` : '';
    return this.request('GET', `/drugs${query}`);
  }

  async getDrug(id) {
    return this.request('GET', `/drugs/${id}`);
  }

  async createDrug(data) {
    return this.request('POST', '/drugs', data);
  }

  async updateDrug(id, data) {
    return this.request('PUT', `/drugs/${id}`, data);
  }

  async deleteDrug(id) {
    return this.request('DELETE', `/drugs/${id}`);
  }

  // Patients
  async getPatients(search = '') {
    const query = search ? `?search=${encodeURIComponent(search)}` : '';
    return this.request('GET', `/patients${query}`);
  }

  async getPatient(id) {
    return this.request('GET', `/patients/${id}`);
  }

  async createPatient(data) {
    return this.request('POST', '/patients', data);
  }

  // Prescriptions
  async createPrescription(data) {
    return this.request('POST', '/prescriptions', data);
  }

  async getPrescriptions() {
    return this.request('GET', '/prescriptions');
  }

  async getPrescription(id) {
    return this.request('GET', `/prescriptions/${id}`);
  }

  async confirmPrescription(id) {
    return this.request('PUT', `/prescriptions/${id}/confirm`);
  }

  // AI Check
  async aiCheck(patientId, items) {
    return this.request('POST', '/ai/check', {
      patient_id: patientId,
      items: items,
    });
  }

  // Alerts
  async getAlerts(severity = null, alertType = null) {
    let query = '';
    const params = [];
    if (severity) params.push(`severity=${severity}`);
    if (alertType) params.push(`alert_type=${alertType}`);
    if (params.length) query = '?' + params.join('&');
    return this.request('GET', `/alerts${query}`);
  }

  async overrideAlert(id, reason) {
    return this.request('PUT', `/alerts/${id}/override`, { override_reason: reason });
  }

  // Dashboard
  async getDashboardStats() {
    return this.request('GET', '/dashboard/stats');
  }
}

export const api = new ApiService();
