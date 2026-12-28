/** Shrink a chosen picture in the browser, so a large phone photo uploads quickly. `square` crops to the middle. */
export async function shrink(file: File, size: number, square = false): Promise<File> {
  if (!/^image\/(png|jpeg|webp)$/.test(file.type)) throw new Error("Choose a PNG, JPEG or WebP picture.");
  const image = await createImageBitmap(file).catch(() => { throw new Error("That picture can't be opened. Try another one."); });
  const w = square ? Math.min(image.width, image.height) : image.width, h = square ? w : image.height;
  const scale = Math.min(1, size / Math.max(w, h));
  const canvas = Object.assign(document.createElement("canvas"), { width: Math.max(1, Math.round(w * scale)), height: Math.max(1, Math.round(h * scale)) });
  canvas.getContext("2d")!.drawImage(image, (image.width - w) / 2, (image.height - h) / 2, w, h, 0, 0, canvas.width, canvas.height);
  image.close();
  const type = file.type === "image/jpeg" ? "image/jpeg" : "image/png"; // PNG keeps a see-through background
  const blob = await new Promise<Blob | null>((done) => canvas.toBlob(done, type, 0.88));
  if (!blob) throw new Error("That picture can't be opened. Try another one.");
  return new File([blob], type === "image/png" ? "picture.png" : "picture.jpg", { type });
}
