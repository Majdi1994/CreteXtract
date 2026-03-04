import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { User, Upload, Loader2 } from "lucide-react";
import { useEffect, useState, useRef } from "react";
import { ProfileAPI, type Profile } from "@/features/profile/api";
import { API_BASE_URL, getStoredAuthToken } from "@/lib/http";
import { toast } from "sonner";

export default function MyPage() {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [photoBlobUrl, setPhotoBlobUrl] = useState<string | null>(null);
  const [photoUploading, setPhotoUploading] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [displayName, setDisplayName] = useState("");
  const [title, setTitle] = useState("");
  const [bio, setBio] = useState("");
  const [projectDescription, setProjectDescription] = useState("");

  const loadProfile = async () => {
    try {
      const data = await ProfileAPI.get();
      setProfile(data);
      setDisplayName(data.displayName ?? "");
      setTitle(data.title ?? "");
      setBio(data.bio ?? "");
      setProjectDescription(data.projectDescription ?? "");
    } catch {
      setProfile(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadProfile();
  }, []);

  // Load profile photo with auth (blob URL) when profile has photoUrl
  useEffect(() => {
    if (!profile?.photoUrl) {
      setPhotoBlobUrl(null);
      return;
    }
    const token = getStoredAuthToken();
    if (!token) return;
    const url = `${API_BASE_URL}/me/profile/photo?t=${Date.now()}`;
    let revoked = false;
    fetch(url, { headers: { Authorization: `Bearer ${token}` } })
      .then((res) => (res.ok ? res.blob() : null))
      .then((blob) => {
        if (revoked) return;
        setPhotoBlobUrl((prev) => {
          if (prev) URL.revokeObjectURL(prev);
          return blob ? URL.createObjectURL(blob) : null;
        });
      })
      .catch(() => setPhotoBlobUrl((prev) => {
        if (prev) URL.revokeObjectURL(prev);
        return null;
      }));
    return () => {
      revoked = true;
      setPhotoBlobUrl((prev) => {
        if (prev) URL.revokeObjectURL(prev);
        return null;
      });
    };
  }, [profile?.photoUrl]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await ProfileAPI.update({
        displayName: displayName.trim() || null,
        title: title.trim() || null,
        bio: bio.trim() || null,
        projectDescription: projectDescription.trim() || null,
      });
      toast.success("Profile saved");
      await loadProfile();
    } catch (e: any) {
      toast.error("Failed to save profile", { description: e?.message });
    } finally {
      setSaving(false);
    }
  };

  const handlePhotoChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setPhotoUploading(true);
    try {
      await ProfileAPI.uploadPhoto(file);
      toast.success("Photo uploaded");
      await loadProfile();
    } catch (e: any) {
      const msg = e?.details?.error ?? e?.message;
      toast.error("Failed to upload photo", { description: msg });
    } finally {
      setPhotoUploading(false);
      e.target.value = "";
    }
  };

  if (loading) {
    return (
      <div className="h-full bg-background flex items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
      </div>
    );
  }

  return (
    <div className="h-full bg-background">
      <div className="border-b border-border bg-card px-6 py-4">
        <div>
          <h1 className="text-2xl font-bold text-foreground">My Page</h1>
          <p className="text-sm text-muted-foreground mt-1">
            Your profile, project description, and photo
          </p>
        </div>
      </div>

      <div className="p-6 max-w-2xl mx-auto space-y-6">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-lg">
              <User className="h-5 w-5 text-primary" />
              Personal information
            </CardTitle>
            <CardDescription>
              Display name, title, and a short bio. Only you see this unless you share your profile.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex flex-col sm:flex-row gap-6">
              <div className="flex flex-col items-center gap-2">
                <div className="relative">
                  <div className="h-24 w-24 rounded-full bg-muted flex items-center justify-center overflow-hidden border-2 border-border">
                    {photoBlobUrl ? (
                      <img src={photoBlobUrl} alt="Profile" className="h-full w-full object-cover" />
                    ) : (
                      <User className="h-12 w-12 text-muted-foreground" />
                    )}
                  </div>
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept=".png,.jpg,.jpeg,.gif,.webp"
                    className="hidden"
                    onChange={handlePhotoChange}
                  />
                  <Button
                    type="button"
                    variant="secondary"
                    size="icon"
                    className="absolute -bottom-1 -right-1 h-8 w-8 rounded-full"
                    onClick={() => fileInputRef.current?.click()}
                    disabled={photoUploading}
                  >
                    {photoUploading ? (
                      <Loader2 className="h-4 w-4 animate-spin" />
                    ) : (
                      <Upload className="h-4 w-4" />
                    )}
                  </Button>
                </div>
                <span className="text-xs text-muted-foreground">Photo (PNG, JPG, GIF, WebP)</span>
              </div>
              <div className="flex-1 space-y-4">
                <div>
                  <Label htmlFor="displayName">Display name</Label>
                  <Input
                    id="displayName"
                    value={displayName}
                    onChange={(e) => setDisplayName(e.target.value)}
                    placeholder="e.g. Jane Doe"
                    className="mt-1"
                  />
                </div>
                <div>
                  <Label htmlFor="title">Title</Label>
                  <Input
                    id="title"
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    placeholder="e.g. PhD Candidate, Research Engineer"
                    className="mt-1"
                  />
                </div>
              </div>
            </div>
            <div>
              <Label htmlFor="bio">Short bio</Label>
              <Textarea
                id="bio"
                value={bio}
                onChange={(e) => setBio(e.target.value)}
                placeholder="A few lines about you and your work..."
                rows={3}
                className="mt-1"
              />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Project description</CardTitle>
            <CardDescription>
              Describe your project or research focus. Useful for collaborators and for your own reference.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Textarea
              value={projectDescription}
              onChange={(e) => setProjectDescription(e.target.value)}
              placeholder="Describe your project, goals, and how you use CreteXtract..."
              rows={6}
              className="resize-y"
            />
          </CardContent>
        </Card>

        <form onSubmit={handleSave}>
          <Button type="submit" disabled={saving}>
            {saving ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : null}
            Save profile
          </Button>
        </form>
      </div>
    </div>
  );
}
