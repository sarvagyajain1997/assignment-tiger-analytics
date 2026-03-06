import { Component, Input, Output, EventEmitter, OnChanges, SimpleChanges } from '@angular/core';
import { FormBuilder, FormGroup, Validators } from '@angular/forms';
import { PricingRecord, PricingService } from '../../services/pricing';

@Component({
  selector: 'app-pricing-edit',
  templateUrl: './pricing-edit.html',
  styleUrls: ['./pricing-edit.css'],
  standalone: false
})
export class PricingEdit implements OnChanges {
  @Input() record: PricingRecord | null = null;
  @Output() save = new EventEmitter<any>();
  @Output() cancel = new EventEmitter<void>();

  editForm: FormGroup;
  isSaving = false;
  error = '';

  constructor(private fb: FormBuilder, private pricingService: PricingService) {
    this.editForm = this.fb.group({
      store_id: ['', Validators.required],
      sku: ['', Validators.required],
      product_name: [''],
      price: [0, [Validators.required, Validators.min(0)]],
      date: ['', Validators.required]
    });
  }

  ngOnChanges(changes: SimpleChanges): void {
    if (changes['record'] && this.record) {
      this.editForm.patchValue({
        store_id: this.record.store_id,
        sku: this.record.sku,
        product_name: this.record.product_name,
        price: this.record.price,
        date: this.record.date
      });
      // Store ID and SKU shouldn't typically be edited as they define the record in many systems
      // Optional: this.editForm.get('sku')?.disable();
    }
  }

  onSubmit(): void {
    if (this.editForm.valid && this.record) {
      this.isSaving = true;
      this.error = '';
      
      this.pricingService.updatePricing(this.record.id, this.editForm.value).subscribe({
        next: (response) => {
          this.isSaving = false;
          this.save.emit(response.record);
        },
        error: (err) => {
          this.isSaving = false;
          this.error = 'Failed to update record. Please try again.';
          console.error(err);
        }
      });
    }
  }

  onCancel(): void {
    this.cancel.emit();
  }
}
