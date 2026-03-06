import { Component, OnInit } from '@angular/core';
import { PricingService, PricingRecord } from '../../services/pricing';
import { Subject } from 'rxjs';
import { debounceTime, distinctUntilChanged } from 'rxjs/operators';

@Component({
  selector: 'app-pricing-grid',
  templateUrl: './pricing-grid.html',
  styleUrls: ['./pricing-grid.css'],
  standalone: false
})
export class PricingGrid implements OnInit {
  records: PricingRecord[] = [];
  
  // Pagination
  currentPage = 1;
  pageSize = 10;
  totalRecords = 0;
  totalPages = 0;
  
  // Search/Filters
  filters = {
    store_id: '',
    sku: '',
    product_name: ''
  };
  filterSubject = new Subject<void>();
  
  // State
  isLoading = false;
  editingRecord: PricingRecord | null = null;
  error = '';

  constructor(private pricingService: PricingService) {
    // Debounce search input to avoid hitting API on every keystroke
    this.filterSubject.pipe(
      debounceTime(500),
      // Only emit if filters have changed
      distinctUntilChanged((prev, curr) => JSON.stringify(this.filters) === JSON.stringify(prev))
    ).subscribe(() => {
      this.currentPage = 1; // Reset to page 1 on new search
      this.loadData();
    });
  }

  ngOnInit(): void {
    this.loadData();
  }

  loadData(): void {
    this.isLoading = true;
    this.error = '';
    
    this.pricingService.getPricing(this.currentPage, this.pageSize, this.filters)
      .subscribe({
        next: (res) => {
          this.records = res.data;
          this.totalRecords = res.total;
          this.totalPages = res.pages;
          this.isLoading = false;
        },
        error: (err) => {
          this.error = 'Failed to load pricing data. Is the backend running?';
          this.isLoading = false;
          console.error(err);
        }
      });
  }

  onFilterChange(): void {
    this.filterSubject.next();
  }
  
  clearFilters(): void {
    this.filters = { store_id: '', sku: '', product_name: '' };
    this.currentPage = 1;
    this.loadData();
  }

  onPageChange(page: number): void {
    if (page >= 1 && page <= this.totalPages && page !== this.currentPage) {
      this.currentPage = page;
      this.loadData();
    }
  }
  
  getPageArray(): number[] {
    const pages = [];
    const maxVisible = 5;
    let start = Math.max(1, this.currentPage - Math.floor(maxVisible / 2));
    let end = Math.min(this.totalPages, start + maxVisible - 1);
    
    if (end - start + 1 < maxVisible) {
      start = Math.max(1, end - maxVisible + 1);
    }
    
    for (let i = start; i <= end; i++) {
        pages.push(i);
    }
    return pages;
  }

  edit(record: PricingRecord): void {
    this.editingRecord = { ...record }; // Create a copy to edit
  }

  onSaveEdit(updatedRecord: PricingRecord): void {
    // Update the record in the grid without a full reload
    const index = this.records.findIndex(r => r.id === updatedRecord.id);
    if (index !== -1) {
      this.records[index] = updatedRecord;
    }
    this.editingRecord = null;
  }

  onCancelEdit(): void {
    this.editingRecord = null;
  }
  
  // Add method to be called from parent when upload finishes
  refreshData(): void {
      this.loadData();
  }
}
