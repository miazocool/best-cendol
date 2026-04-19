import { Component, Inject } from '@angular/core';
import { FormBuilder, FormGroup, Validators } from '@angular/forms';
import { MatDialogRef, MAT_DIALOG_DATA } from '@angular/material/dialog';
import { MatSnackBar } from '@angular/material/snack-bar';

import { Employee } from '../../../models/employee.model';
import { EmployeeService } from '../../../services/employee.service';

@Component({
  selector: 'app-employee-form-dialog',
  templateUrl: './employee-form-dialog.component.html',
  styleUrls: ['./employee-form-dialog.component.scss'],
})
export class EmployeeFormDialogComponent {
  form: FormGroup;
  isLoading = false;
  isEdit: boolean;

  constructor(
    private fb: FormBuilder,
    private empService: EmployeeService,
    private snack: MatSnackBar,
    private dialogRef: MatDialogRef<EmployeeFormDialogComponent>,
    @Inject(MAT_DIALOG_DATA) public data: Employee | null,
  ) {
    this.isEdit = !!data;
    this.form = this.fb.group({
      no_kp:     [data?.no_kp ?? '',    Validators.required],
      nama:      [data?.nama ?? '',     Validators.required],
      panggilan: [data?.panggilan ?? ''],
      email:     [data?.email ?? '',    [Validators.required, Validators.email]],
      gaji:      [data?.gaji ?? 0,      [Validators.required, Validators.min(0)]],
      per_jam:   [data?.per_jam ?? 0,   [Validators.required, Validators.min(0)]],
      total_jam: [data?.total_jam ?? 0, [Validators.required, Validators.min(0)]],
    });

    if (this.isEdit) {
      this.form.get('no_kp')?.disable();
    }
  }

  onSubmit(): void {
    if (this.form.invalid) return;
    this.isLoading = true;

    const payload = this.form.getRawValue() as Partial<Employee>;
    const op = this.isEdit
      ? this.empService.update(this.data!.id, payload)
      : this.empService.create(payload);

    op.subscribe({
      next: () => {
        this.isLoading = false;
        this.snack.open(
          `Pekerja berjaya ${this.isEdit ? 'dikemaskini' : 'ditambah'}`,
          'Tutup', { duration: 3000 },
        );
        this.dialogRef.close(true);
      },
      error: err => {
        this.isLoading = false;
        this.snack.open((err.error?.message as string) || 'Operasi gagal', 'Tutup', { duration: 3000 });
      },
    });
  }

  cancel(): void { this.dialogRef.close(false); }
}
