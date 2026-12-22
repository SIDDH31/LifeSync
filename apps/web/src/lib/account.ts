// Only the public CDN build links across origins. No API requests cross sites.
export function accountPath(path: "/login/" | "/register/") {
  return (process.env.NEXT_PUBLIC_LIFESYNC_APP_ORIGIN ?? "") + path;
}
