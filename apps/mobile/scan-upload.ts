import { ApiError, read, type Client, type Wire } from "@shelfpilot/client";
import * as Crypto from "expo-crypto";
import { File, FileMode, Paths } from "expo-file-system";
import { createUploadTask, FileSystemUploadType } from "expo-file-system/legacy";
import * as SecureStore from "expo-secure-store";

export type PendingPhoto = {
  uri: string; size: number; digest: string; key: string; shelf: string; scanId?: string; sent?: boolean;
};

const maxPhotoBytes = 8 * 1024 * 1024;

export class PhotoError extends Error {}

export async function preparePhoto(source: File, shelf: string): Promise<PendingPhoto> {
  const handle = source.open(FileMode.ReadOnly);
  let bytes: Uint8Array<ArrayBuffer>;
  try {
    bytes = await handle.readBytes(maxPhotoBytes + 1);
  } finally {
    handle.close();
  }
  if (bytes.length > maxPhotoBytes) throw new PhotoError("This photo is too large. Choose a JPEG up to 8 MiB.");
  if (bytes[0] !== 255 || bytes[1] !== 216 || bytes[2] !== 255) {
    throw new PhotoError("This file is not a readable JPEG. Choose another photo.");
  }
  const hash = await Crypto.digest(Crypto.CryptoDigestAlgorithm.SHA256, bytes);
  const digest = Array.from(new Uint8Array(hash), (byte) => byte.toString(16).padStart(2, "0")).join("");
  const key = Crypto.randomUUID();
  const saved = new File(Paths.document, `shelf-${key}.jpg`);
  try {
    saved.write(bytes);
  } catch (error) {
    removePhoto(saved.uri);
    throw error;
  }
  return { uri: saved.uri, size: bytes.length, digest, key, shelf };
}

export function photoKey(user: string, store: string) { return `shelf-upload.${user}.${store}`; }

export async function rememberPhoto(key: string, photo: PendingPhoto, previousUri?: string) {
  try {
    await SecureStore.setItemAsync(key, JSON.stringify(photo));
  } catch (error) {
    if (previousUri !== undefined && previousUri !== photo.uri) removePhoto(photo.uri);
    throw error;
  }
  if (previousUri && previousUri !== photo.uri) removePhoto(previousUri);
}

export function removePhoto(uri: string) {
  try {
    const file = new File(uri);
    if (file.exists) file.delete();
  } catch {
    console.warn("Could not remove a private scan draft file.");
  }
}

export async function clearPhoto(key: string, photo: PendingPhoto) {
  await SecureStore.deleteItemAsync(key);
  removePhoto(photo.uri);
}

export async function restorePhoto(key: string): Promise<PendingPhoto | undefined> {
  const raw = await SecureStore.getItemAsync(key);
  if (raw) {
    let photo: PendingPhoto;
    try {
      photo = JSON.parse(raw);
      if (!photo || typeof photo.uri !== "string" || typeof photo.shelf !== "string" ||
          typeof photo.key !== "string" || !/^[a-f0-9]{64}$/.test(photo.digest) ||
          !Number.isInteger(photo.size) || photo.size <= 0 || photo.size > maxPhotoBytes) throw new Error();
    } catch {
      // Keep unknown metadata until a replacement is saved successfully.
      throw new PhotoError("The saved photo could not be reopened. Choose a photo to continue.");
    }
    return photo;
  }
}

export async function uploadPhoto(
  api: Client, store: string, photo: PendingPhoto, save: (photo: PendingPhoto) => Promise<void>,
  report: (sent: number, total: number) => void,
  setCancel: (cancel: (() => Promise<void>) | null) => void,
) {
  const path = { store_id: store };
  let scanId = photo.scanId;
  let intent: Wire["UploadIntent"] | undefined;
  if (!scanId) {
    const created = await read(api.POST("/v1/stores/{store_id}/scans", {
      params: { path, header: { "Idempotency-Key": photo.key } },
      body: { shelf_id: photo.shelf, image: {
        content_type: "image/jpeg", size_bytes: photo.size, sha256: photo.digest,
      } },
    }));
    scanId = created.scan_id;
    intent = created.upload;
    photo = { ...photo, scanId };
    await save(photo);
  }
  const target = { ...path, scan_id: scanId };
  const current = await read(api.GET("/v1/stores/{store_id}/scans/{scan_id}", {
    params: { path: target },
  }));
  if (current.status !== "CREATED") return current;
  const renew = () => read(api.POST("/v1/stores/{store_id}/scans/{scan_id}/upload-intent", {
    params: { path: target },
  }));
  const put = async (link: Wire["UploadIntent"]) => {
    if (!new File(photo.uri).exists) throw new PhotoError("Choose the original JPEG to resume this scan.");
    const job = createUploadTask(link.url, photo.uri, {
      httpMethod: "PUT", uploadType: FileSystemUploadType.BINARY_CONTENT, headers: link.required_headers,
    }, (progress) => report(progress.totalBytesSent, progress.totalBytesExpectedToSend));
    let paused = false;
    setCancel(async () => {
      paused = true;
      try { await job.cancelAsync(); }
      catch (error) { paused = false; throw error; }
    });
    try {
      const result = await job.uploadAsync();
      if (!result) throw new PhotoError("Upload paused. Retry to continue this scan.");
      return result.status;
    } catch (error) {
      if (paused) throw new PhotoError("Upload paused. Retry to continue this scan.");
      throw error;
    } finally {
      setCancel(null);
    }
  };
  const send = async () => {
    if (!intent || Date.parse(intent.expires_at) <= Date.now() + 5_000) intent = await renew();
    let status = await put(intent);
    if (status === 401 || status === 403) status = await put(await renew());
    if (status < 200 || status >= 300) throw new Error("The photo could not be uploaded. Retry this scan.");
    photo = { ...photo, sent: true };
    await save(photo);
  };
  const finish = () => read(api.POST("/v1/stores/{store_id}/scans/{scan_id}/upload-complete", {
    params: { path: target, header: { "Idempotency-Key": photo.key } }, body: { sha256: photo.digest },
  }));
  if (!photo.sent) await send();
  try {
    return await finish();
  } catch (error) {
    if (!(error instanceof ApiError) || error.problem?.details.reason_code !== "UPLOAD_MISSING") throw error;
    await send();
    return finish();
  }
}
