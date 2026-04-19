export interface Employee {
  // Stored
  id: number;
  no_kp: string;
  nama: string;
  panggilan: string;
  email: string;
  gaji: number;
  per_jam: number;
  total_jam: number;
  // Computed by backend
  epf_pekerja: number;
  epf_majikan: number;
  total_epf: number;
  gaji_tolak_epf_pekerja: number;
  gaji_total_jam: number;
  epf_pekerja_sebenar: number;
  epf_majikan_sebenar: number;
  beza_epf_pekerja: number;
  beza_epf_majikan: number;
  beza_total_epf: number;
  gaji_bank_in: number;
}
