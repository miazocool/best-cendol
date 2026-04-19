import { Component, OnInit, AfterViewInit, ViewChild } from '@angular/core';
import { MatTableDataSource } from '@angular/material/table';
import { MatPaginator } from '@angular/material/paginator';
import { MatSort } from '@angular/material/sort';
import { MatSnackBar } from '@angular/material/snack-bar';
import { MatDialog } from '@angular/material/dialog';

import { Employee } from '../../models/employee.model';
import { EmployeeService } from '../../services/employee.service';
import { EmployeeFormDialogComponent } from './employee-form-dialog/employee-form-dialog.component';

@Component({
  selector: 'app-dashboard',
  templateUrl: './dashboard.page.html',
  styleUrls: ['./dashboard.page.scss'],
})
export class DashboardPage implements OnInit, AfterViewInit {
  readonly columns = [
    'no_kp', 'nama', 'panggilan', 'gaji', 'per_jam',
    'epf_pekerja', 'epf_majikan', 'total_epf',
    'gaji_tolak_epf_pekerja', 'total_jam', 'gaji_total_jam',
    'epf_pekerja_sebenar', 'epf_majikan_sebenar',
    'beza_epf_pekerja', 'beza_epf_majikan', 'beza_total_epf',
    'gaji_bank_in', 'actions',
  ];

  dataSource = new MatTableDataSource<Employee>();
  isLoading = false;
  isSendingAll = false;
  currentPeriod = new Date().toLocaleDateString('ms-MY', { month: 'long', year: 'numeric' });

  downloadingIds = new Set<number>();
  sendingIds = new Set<number>();

  @ViewChild(MatPaginator) paginator!: MatPaginator;
  @ViewChild(MatSort) sort!: MatSort;

  constructor(
    private empService: EmployeeService,
    private snack: MatSnackBar,
    private dialog: MatDialog,
  ) {}

  ngOnInit(): void { this.loadEmployees(); }

  ngAfterViewInit(): void {
    this.dataSource.paginator = this.paginator;
    this.dataSource.sort = this.sort;
  }

  loadEmployees(): void {
    this.isLoading = true;
    this.empService.getAll().subscribe({
      next: list => { this.dataSource.data = list; this.isLoading = false; },
      error: () => {
        this.snack.open('Gagal memuatkan senarai pekerja', 'Tutup', { duration: 3000 });
        this.isLoading = false;
      },
    });
  }

  applyFilter(event: Event): void {
    this.dataSource.filter = (event.target as HTMLInputElement).value.trim().toLowerCase();
    this.dataSource.paginator?.firstPage();
  }

  downloadPayslip(emp: Employee): void {
    this.downloadingIds.add(emp.id);
    this.empService.downloadPayslip(emp.id, this.currentPeriod).subscribe({
      next: blob => {
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `slipgaji_${emp.no_kp}_${new Date().toISOString().slice(0, 7)}.pdf`;
        a.click();
        URL.revokeObjectURL(url);
        this.downloadingIds.delete(emp.id);
        this.snack.open(`Slip gaji dimuat turun: ${emp.nama}`, 'Tutup', { duration: 3000 });
      },
      error: () => {
        this.downloadingIds.delete(emp.id);
        this.snack.open('Muat turun gagal', 'Tutup', { duration: 3000 });
      },
    });
  }

  sendPayslip(emp: Employee): void {
    this.sendingIds.add(emp.id);
    this.empService.sendPayslip(emp.id, this.currentPeriod).subscribe({
      next: res => {
        this.sendingIds.delete(emp.id);
        this.snack.open(res.message, 'Tutup', { duration: 4000 });
      },
      error: err => {
        this.sendingIds.delete(emp.id);
        this.snack.open((err.error?.message as string) || 'Penghantaran gagal', 'Tutup', { duration: 4000 });
      },
    });
  }

  sendAllPayslips(): void {
    this.isSendingAll = true;
    this.empService.sendAllPayslips(this.currentPeriod).subscribe({
      next: res => {
        this.isSendingAll = false;
        this.snack.open(
          `Berjaya: ${res.sent?.length ?? 0}  |  Gagal: ${res.failed?.length ?? 0}`,
          'Tutup', { duration: 5000 },
        );
      },
      error: err => {
        this.isSendingAll = false;
        this.snack.open((err.error?.message as string) || 'Penghantaran gagal', 'Tutup', { duration: 4000 });
      },
    });
  }

  openAddDialog(): void {
    this.dialog.open(EmployeeFormDialogComponent, {
      width: '640px', maxWidth: '95vw', data: null,
    }).afterClosed().subscribe(saved => { if (saved) this.loadEmployees(); });
  }

  openEditDialog(emp: Employee): void {
    this.dialog.open(EmployeeFormDialogComponent, {
      width: '640px', maxWidth: '95vw', data: emp,
    }).afterClosed().subscribe(saved => { if (saved) this.loadEmployees(); });
  }

  rm(value: number): string {
    return `RM ${value.toLocaleString('en-MY', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  }
}
