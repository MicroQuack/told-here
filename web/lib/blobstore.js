// Private Vercel Blob storage behind the small interface lib/intake.js expects.
import { put, get, head, del, list, BlobNotFoundError } from "@vercel/blob";

const opts = { access: "private", addRandomSuffix: false };

export const blobStore = {
  async getJSON(path) {
    const r = await get(path, { access: "private", useCache: false });
    if (!r || r.statusCode !== 200) return null;
    return JSON.parse(await new Response(r.stream).text());
  },
  async putJSON(path, obj, { overwrite }) {
    await put(path, JSON.stringify(obj, null, 2), { ...opts, allowOverwrite: overwrite, contentType: "application/json" });
  },
  async putBytes(path, bytes, mime) {
    await put(path, bytes, { ...opts, allowOverwrite: false, contentType: mime || "application/octet-stream" });
  },
  async exists(path) {
    try {
      await head(path);
      return true;
    } catch (e) {
      if (e instanceof BlobNotFoundError) return false;
      throw e;
    }
  },
  async getBytes(path) {
    const r = await get(path, { access: "private", useCache: false });
    if (!r || r.statusCode !== 200) throw new Error("blob not found");
    return Buffer.from(await new Response(r.stream).arrayBuffer());
  },
  async listPaths(prefix) {
    let cursor;
    const out = [];
    do {
      const r = await list({ prefix, cursor });
      out.push(...r.blobs.map((b) => b.pathname));
      cursor = r.hasMore ? r.cursor : undefined;
    } while (cursor);
    return out;
  },
  async del(path) {
    if (await this.exists(path)) await del(path);
  },
  async delPrefix(prefix) {
    let cursor, count = 0;
    do {
      const r = await list({ prefix, cursor });
      if (r.blobs.length) await del(r.blobs.map((b) => b.url));
      count += r.blobs.length;
      cursor = r.hasMore ? r.cursor : undefined;
    } while (cursor);
    return count;
  },
};
