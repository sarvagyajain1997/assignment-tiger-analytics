import { NgModule } from '@angular/core';
import { BrowserModule } from '@angular/platform-browser';
import { FormsModule, ReactiveFormsModule } from '@angular/forms';
import { HttpClientModule } from '@angular/common/http';
import { CommonModule } from '@angular/common';

import { AppRoutingModule } from './app-routing-module';
import { AppComponent } from './app';
import { Upload } from './components/upload/upload';
import { PricingGrid } from './components/pricing-grid/pricing-grid';
import { PricingEdit } from './components/pricing-edit/pricing-edit';

@NgModule({
  declarations: [
    AppComponent,
    Upload,
    PricingGrid,
    PricingEdit
  ],
  imports: [
    BrowserModule,
    AppRoutingModule,
    FormsModule,
    ReactiveFormsModule,
    HttpClientModule,
    CommonModule
  ],
  providers: [],
  bootstrap: [AppComponent]
})
export class AppModule { }
