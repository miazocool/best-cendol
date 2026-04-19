import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { Employee } from '../models/employee.model';
import { environment } from '../../environments/environment';

@Injectable({ providedIn: 'root' })
export class EmployeeService {
  private readonly apiUrl = `${environment.apiUrl}/employees`;

  constructor(private http: HttpClient) {}

  getAll(): Observable<Employee[]> {
    return this.http.get<Employee[]>(this.apiUrl);
  }

  getOne(id: number): Observable<Employee> {
    return this.http.get<Employee>(`${this.apiUrl}/${id}`);
  }

  create(payload: Partial<Employee>): Observable<Employee> {
    return this.http.post<Employee>(this.apiUrl, payload);
  }

  update(id: number, payload: Partial<Employee>): Observable<Employee> {
    return this.http.put<Employee>(`${this.apiUrl}/${id}`, payload);
  }

  remove(id: number): Observable<unknown> {
    return this.http.delete(`${this.apiUrl}/${id}`);
  }

  downloadPayslip(id: number, period?: string): Observable<Blob> {
    const params: Record<string, string> = {};
    if (period) params['period'] = period;
    return this.http.get(`${this.apiUrl}/${id}/payslip`, {
      params,
      responseType: 'blob',
    });
  }

  sendPayslip(id: number, period?: string): Observable<{ message: string }> {
    return this.http.post<{ message: string }>(
      `${this.apiUrl}/${id}/send-payslip`,
      { period },
    );
  }

  sendAllPayslips(period?: string): Observable<{ sent: string[]; failed: { name: string; error: string }[] }> {
    return this.http.post<{ sent: string[]; failed: { name: string; error: string }[] }>(
      `${this.apiUrl}/send-all-payslips`,
      { period },
    );
  }
}
