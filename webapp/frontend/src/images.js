const CLOUDINARY = /^(https:\/\/res\.cloudinary\.com\/[\w-]+\/image\/upload\/)(v\d+\/.+)$/;

/**
 * The same picture, same width and height, in a lighter file: Cloudinary picks the format and quality.
 * Pictures served by the backend itself ("/files/…") are returned unchanged.
 */
export const compressed = (url) => (url ? url.replace(CLOUDINARY, '$1f_auto,q_auto/$2') : url);
