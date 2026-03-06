import { Component } from '@angular/core';
import { PricingService } from '../../services/pricing';

@Component({
  selector: 'app-upload',
  templateUrl: './upload.html',
  styleUrls: ['./upload.css'],
  standalone: false
})
export class Upload {
  selectedFile: File | null = null;
  message: string = '';
  isError: boolean = false;
  isUploading: boolean = false;

  constructor(private pricingService: PricingService) {}

  onFileSelected(event: any): void {
    const file: File = event.target.files[0];
    if (file && file.name.endsWith('.csv')) {
      this.selectedFile = file;
      this.message = '';
    } else {
      this.selectedFile = null;
      this.message = 'Please select a valid CSV file.';
      this.isError = true;
    }
  }

  onUpload(): void {
    if (!this.selectedFile) return;

    this.isUploading = true;
    this.message = '';
    
    this.pricingService.uploadCsv(this.selectedFile).subscribe({
      next: (response) => {
        this.message = `Successfully uploaded: ${response.created} created, ${response.updated} updated.`;
        this.isError = false;
        this.isUploading = false;
        this.selectedFile = null;
        // Reset file input
        const fileInput = document.getElementById('csvFile') as HTMLInputElement;
        if(fileInput) fileInput.value = '';
      },
      error: (err) => {
        this.message = err.error?.error || 'An error occurred during upload.';
        this.isError = true;
        this.isUploading = false;
      }
    });
  }
}
