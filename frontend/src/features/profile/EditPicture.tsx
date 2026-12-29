/** Changing your own picture. */
import { api } from "@/api";
import { PictureButton } from "@/app/form";
import { Act, Avatar } from "@/app/kit";
import { useMeta, useRun } from "@/lib/core";

/** Everyone can change their picture. It's saved straight away. */
export function EditPicture({ name }: { name: string }) {
  const { user } = useMeta();
  const run = useRun();
  return <div className="flex flex-wrap items-center gap-4"><Avatar name={name} photo={user.photo} className="size-20 text-2xl" />
    <div className="grid gap-2"><div className="flex flex-wrap gap-2"><PictureButton path="/auth/photo" size={400} square done="Profile picture changed">{user.photo ? "Change picture" : "Upload picture"}</PictureButton>
      {user.photo && <Act variant="ghost" onClick={() => run(() => api.del("/auth/photo"), "Profile picture removed")}>Remove</Act>}</div>
      <p className="text-xs text-muted-foreground">PNG, JPEG or WebP. Saved as soon as you choose it.</p></div></div>;
}
