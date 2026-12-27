// DermScope Vision · komponen antarmuka beranimasi. Satu bundel, dipilih lewat atribut data-jenis.
import { alur } from "./alur.js";
import { arsitektur } from "./arsitektur.js";
import { banding } from "./banding.js";
import { hitung, kepala } from "./kepala.js";
import { konsep } from "./konsep.js";
import { mikro } from "./mikro.js";
import { pusaran } from "./pusaran.js";
import { ukur } from "./ukur.js";

const JENIS = { alur, arsitektur, banding, hitung, kepala, konsep, mikro, pusaran, ukur };

export function mount(root, data, api) {
  const nama = root.querySelector("[data-jenis]")?.dataset.jenis;
  if (!JENIS[nama]) throw new Error("Komponen tidak dikenal");
  return JENIS[nama](root, data || {}, api) || { tutup() {} };
}
