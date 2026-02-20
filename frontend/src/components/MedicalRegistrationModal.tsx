import { useState, useEffect } from 'react';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { supabase } from '@/integrations/supabase/client';
import { useAuthStore } from '@/stores/authStore';
import { Heart, Loader2 } from 'lucide-react';
import { toast } from 'sonner';

interface MedicalRegistrationModalProps {
  open: boolean;
  onComplete: () => void;
}

export function MedicalRegistrationModal({ open, onComplete }: MedicalRegistrationModalProps) {
  const { user, profile, fetchProfile } = useAuthStore();
  const [saving, setSaving] = useState(false);
  const [form, setForm] = useState({
    full_name: '',
    age: '',
    gender: '',
    blood_group: '',
    height_cm: '',
    weight_kg: '',
    allergies: '',
    medical_conditions: '',
    current_medications: '',
    emergency_contact: '',
  });

  // when the modal opens or profile changes, populate form with existing values
  useEffect(() => {
    if (open && profile) {
      setForm({
        full_name: profile.full_name || '',
        age: profile.age != null ? String(profile.age) : '',
        gender: profile.gender || '',
        blood_group: profile.blood_group || '',
        height_cm: profile.height_cm != null ? String(profile.height_cm) : '',
        weight_kg: profile.weight_kg != null ? String(profile.weight_kg) : '',
        allergies: profile.allergies || '',
        medical_conditions: profile.medical_conditions || '',
        current_medications: profile.current_medications || '',
        emergency_contact: profile.emergency_contact || '',
      });
    }
  }, [open, profile]);

  const update = (key: string, value: string) => setForm((p) => ({ ...p, [key]: value }));

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) return;
    setSaving(true);
    const { error } = await supabase
      .from('profiles')
      .update({
        full_name: form.full_name,
        age: form.age ? parseInt(form.age) : null,
        gender: form.gender || null,
        blood_group: form.blood_group || null,
        height_cm: form.height_cm ? parseFloat(form.height_cm) : null,
        weight_kg: form.weight_kg ? parseFloat(form.weight_kg) : null,
        allergies: form.allergies || null,
        medical_conditions: form.medical_conditions || null,
        current_medications: form.current_medications || null,
        emergency_contact: form.emergency_contact || null,
        onboarding_complete: true,
      })
      .eq('user_id', user.id);
    setSaving(false);
    if (error) {
      toast.error('Failed to save medical info');
    } else {
      toast.success('Medical profile saved!');
      await fetchProfile(user.id);
      onComplete();
    }
  };

  return (
    <Dialog open={open} onOpenChange={(state) => {
        if (!state) {
          // fire parent handler when dialog is closed via close button or overlay
          onComplete();
        }
      }}>
      <DialogContent className="sm:max-w-lg max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <div className="flex items-center gap-2 mb-1">
            <div className="p-2 rounded-lg gradient-hero">
              <Heart className="h-5 w-5 text-primary-foreground" />
            </div>
            <DialogTitle className="font-display text-xl">Medical Profile</DialogTitle>
          </div>
          <DialogDescription>
            Help us personalize your diagnosis experience by sharing your medical details.
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="space-y-4 mt-2">
          <div className="grid grid-cols-2 gap-4">
            <div className="col-span-2">
              <Label htmlFor="full_name">Full Name *</Label>
              <Input id="full_name" required value={form.full_name} onChange={(e) => update('full_name', e.target.value)} placeholder="John Doe" />
            </div>
            <div>
              <Label htmlFor="age">Age</Label>
              <Input id="age" type="number" min="1" max="150" value={form.age} onChange={(e) => update('age', e.target.value)} placeholder="25" />
            </div>
            <div>
              <Label htmlFor="gender">Gender</Label>
              <Select value={form.gender} onValueChange={(v) => update('gender', v)}>
                <SelectTrigger><SelectValue placeholder="Select" /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="male">Male</SelectItem>
                  <SelectItem value="female">Female</SelectItem>
                  <SelectItem value="other">Other</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div>
              <Label htmlFor="blood_group">Blood Group</Label>
              <Select value={form.blood_group} onValueChange={(v) => update('blood_group', v)}>
                <SelectTrigger><SelectValue placeholder="Select" /></SelectTrigger>
                <SelectContent>
                  {['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'].map((b) => (
                    <SelectItem key={b} value={b}>{b}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div>
              <Label htmlFor="height_cm">Height (cm)</Label>
              <Input id="height_cm" type="number" value={form.height_cm} onChange={(e) => update('height_cm', e.target.value)} placeholder="170" />
            </div>
            <div>
              <Label htmlFor="weight_kg">Weight (kg)</Label>
              <Input id="weight_kg" type="number" value={form.weight_kg} onChange={(e) => update('weight_kg', e.target.value)} placeholder="70" />
            </div>
            <div className="col-span-2">
              <Label htmlFor="allergies">Allergies</Label>
              <Textarea id="allergies" value={form.allergies} onChange={(e) => update('allergies', e.target.value)} placeholder="e.g. Penicillin, Peanuts..." rows={2} />
            </div>
            <div className="col-span-2">
              <Label htmlFor="medical_conditions">Existing Medical Conditions</Label>
              <Textarea id="medical_conditions" value={form.medical_conditions} onChange={(e) => update('medical_conditions', e.target.value)} placeholder="e.g. Diabetes, Hypertension..." rows={2} />
            </div>
            <div className="col-span-2">
              <Label htmlFor="current_medications">Current Medications</Label>
              <Textarea id="current_medications" value={form.current_medications} onChange={(e) => update('current_medications', e.target.value)} placeholder="e.g. Metformin 500mg..." rows={2} />
            </div>
            <div className="col-span-2">
              <Label htmlFor="emergency_contact">Emergency Contact</Label>
              <Input id="emergency_contact" value={form.emergency_contact} onChange={(e) => update('emergency_contact', e.target.value)} placeholder="+1 234 567 890" />
            </div>
          </div>
          <Button type="submit" className="w-full gradient-hero text-primary-foreground" disabled={saving || !form.full_name}>
            {saving ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : null}
            Save & Continue
          </Button>
        </form>
      </DialogContent>
    </Dialog>
  );
}
