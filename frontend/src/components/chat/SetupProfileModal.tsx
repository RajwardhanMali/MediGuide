import { useState } from "react";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";

interface SetupProfileModalProps {
  open: boolean;
  onComplete: (age: number, sex: "male" | "female") => void;
}

export function SetupProfileModal({ open, onComplete }: SetupProfileModalProps) {
  const [age, setAge] = useState(0);
  const [sex, setSex] = useState<"male" | "female" | "">("");

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (age > 0 && (sex === "male" || sex === "female")) {
      onComplete(age, sex as "male" | "female");
    }
  };

  return (
    <Dialog open={open}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Before we begin...</DialogTitle>
          <DialogDescription>
            This helps us personalise your assessment.
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="space-y-4 mt-2">
          <div>
            <Label htmlFor="setup-age">Age</Label>
            <Input
              id="setup-age"
              type="number"
              min={1}
              value={age > 0 ? age : ""}
              onChange={(e) => setAge(parseInt(e.target.value, 10) || 0)}
              required
            />
          </div>
          <div>
            <Label>Sex</Label>
            <RadioGroup
              value={sex}
              onValueChange={(v) => setSex(v as "male" | "female")}
              className="flex gap-4"
            >
              <Label className="flex items-center gap-1">
                <RadioGroupItem value="male" /> Male
              </Label>
              <Label className="flex items-center gap-1">
                <RadioGroupItem value="female" /> Female
              </Label>
            </RadioGroup>
          </div>
          <Button type="submit" className="w-full" disabled={age <= 0 || !sex}>
            Start Chat →
          </Button>
        </form>
      </DialogContent>
    </Dialog>
  );
}
