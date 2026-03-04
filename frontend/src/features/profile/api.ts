import { http } from "@/lib/http";

export type Profile = {
  displayName: string | null;
  title: string | null;
  bio: string | null;
  projectDescription: string | null;
  photoUrl: string | null;
  updatedAt: string | null;
};

export type ProfileUpdate = {
  displayName?: string | null;
  title?: string | null;
  bio?: string | null;
  projectDescription?: string | null;
};

export const ProfileAPI = {
  get: () => http<Profile>("/me/profile"),
  update: (data: ProfileUpdate) =>
    http<{ ok: boolean }>("/me/profile", {
      method: "PUT",
      body: JSON.stringify(data),
    }),
  uploadPhoto: (file: File) => {
    const form = new FormData();
    form.append("photo", file);
    return http<{ ok: boolean; photoUrl: string }>("/me/profile/photo", {
      method: "POST",
      body: form,
    });
  },
};
