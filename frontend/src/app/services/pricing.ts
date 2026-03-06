import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';

export interface PricingRecord {
  id: number;
  store_id: string;
  sku: string;
  product_name: string;
  price: number;
  date: string;
}

export interface PaginatedResponse {
  data: PricingRecord[];
  total: number;
  pages: number;
  current_page: number;
}

@Injectable({
  providedIn: 'root'
})
export class PricingService {
  private apiUrl = 'http://localhost:5000/api';

  constructor(private http: HttpClient) { }

  uploadCsv(file: File): Observable<any> {
    const formData = new FormData();
    formData.append('file', file);
    return this.http.post(`${this.apiUrl}/upload`, formData);
  }

  getPricing(page: number = 1, limit: number = 50, filters: any = {}): Observable<PaginatedResponse> {
    let params = new HttpParams()
      .set('page', page.toString())
      .set('limit', limit.toString());

    if (filters.store_id) params = params.set('store_id', filters.store_id);
    if (filters.sku) params = params.set('sku', filters.sku);
    if (filters.product_name) params = params.set('product_name', filters.product_name);

    return this.http.get<PaginatedResponse>(`${this.apiUrl}/pricing`, { params });
  }

  updatePricing(id: number, data: Partial<PricingRecord>): Observable<any> {
    return this.http.put(`${this.apiUrl}/pricing/${id}`, data);
  }
}
