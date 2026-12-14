import { ApiError, read, type Client, type Wire } from "@shelfpilot/client";
import * as Crypto from "expo-crypto";
import { File, Paths } from "expo-file-system";
import { createUploadTask, FileSystemUploadType } from "expo-file-system/legacy";
import * as SecureStore from "expo-secure-store";

export type PendingPhoto = {
  uri: string; size: number; digest: string; key: string; shelf: string; scanId?: string; sent?: boolean;
};

export async function preparePhoto(uri: string, shelf: string): Promise<PendingPhoto> {
  const source = new File(uri);
  if (!source.size || source.size > 8 * 1024 * 1024) throw new Error("Choose a JPEG under 8 MiB.");
  const bytes = await source.bytes();
  if (bytes[0] !== 255 || bytes[1] !== 216 || bytes[2] !== 255) throw new Error("Choose a JPEG photo.");
  const hash = await Crypto.digest(Crypto.CryptoDigestAlgorithm.SHA256, bytes);
  const digest = Array.from(new Uint8Array(hash), (byte) => byte.toString(16).padStart(2, "0")).join("");
  const key = Crypto.randomUUID();
  const saved = new File(Paths.document, `shelf-${key}.jpg`);
  source.copy(saved);
  return { uri: saved.uri, size: bytes.length, digest, key, shelf };
}

export function photoKey(user: string, store: string) { return `shelf-upload.${user}.${store}`; }

export async function rememberPhoto(key: string, photo: PendingPhoto) {
  await SecureStore.setItemAsync(key, JSON.stringify(photo));
}

export async function clearPhoto(key: string, photo: PendingPhoto) {
  await SecureStore.deleteItemAsync(key);
  const file = new File(photo.uri);
  if (file.exists) file.delete();
}

export async function restorePhoto(key: string): Promise<PendingPhoto | undefined> {
  const raw = await SecureStore.getItemAsync(key);
  if (raw) {
    const photo: PendingPhoto = JSON.parse(raw);
    if (new File(photo.uri).exists || photo.sent) return photo;
    await SecureStore.deleteItemAsync(key);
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
    const job = createUploadTask(link.url, photo.uri, {
      httpMethod: "PUT", uploadType: FileSystemUploadType.BINARY_CONTENT, headers: link.required_headers,
    }, (progress) => report(progress.totalBytesSent, progress.totalBytesExpectedToSend));
    setCancel(() => job.cancelAsync());
    try {
      const result = await job.uploadAsync();
      if (!result) throw new Error("Upload paused. Retry to continue this scan.");
      return result.status;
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
