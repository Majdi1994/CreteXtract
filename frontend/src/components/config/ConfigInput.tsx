import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Switch } from "@/components/ui/switch";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Button } from "@/components/ui/button";
import { Eye, EyeOff, RotateCcw, Save } from "lucide-react";
import { useState, useEffect } from "react";
import type { ConfigEntry } from "@/features/config/api";

interface ConfigInputProps {
  entry: ConfigEntry;
  onChange: (value: string) => void;
  onReset?: () => void;
  disabled?: boolean;
}

export function ConfigInput({ entry, onChange, onReset, disabled }: ConfigInputProps) {
  const [showSecret, setShowSecret] = useState(false);
  const [localValue, setLocalValue] = useState(entry.value);
  const [isDirty, setIsDirty] = useState(false);

  useEffect(() => {
    setLocalValue(entry.value);
    setIsDirty(false);
  }, [entry.value]);

  const handleLocalChange = (newValue: string) => {
    setLocalValue(newValue);
    setIsDirty(newValue !== entry.value);
  };

  const handleSave = () => {
    if (isDirty) {
      onChange(localValue);
      setIsDirty(false);
    }
  };

  const renderInput = () => {
    switch (entry.inputType) {
      case "switch":
        return (
          <Switch
            checked={entry.value === "true"}
            onCheckedChange={(checked) => onChange(checked.toString())}
            disabled={disabled}
          />
        );

      case "select":
        return (
          <Select value={entry.value} onValueChange={onChange} disabled={disabled}>
            <SelectTrigger className="w-full">
              <SelectValue placeholder="Select..." />
            </SelectTrigger>
            <SelectContent>
              {entry.allowedValues.map((option) => (
                <SelectItem key={option} value={option}>
                  {option}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        );

      case "multiselect":
        // For multiselect, value is JSON array string
        const selectedValues: string[] = (() => {
          try {
            return JSON.parse(entry.value || "[]");
          } catch {
            return [];
          }
        })();
        return (
          <div className="space-y-2">
            {entry.allowedValues.map((option) => (
              <label key={option} className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={selectedValues.includes(option)}
                  onChange={(e) => {
                    const newValues = e.target.checked
                      ? [...selectedValues, option]
                      : selectedValues.filter((v) => v !== option);
                    onChange(JSON.stringify(newValues));
                  }}
                  disabled={disabled}
                  className="rounded border-input"
                />
                {option}
              </label>
            ))}
          </div>
        );

      case "textarea":
        return (
          <div className="flex flex-col gap-2">
            <Textarea
              value={localValue}
              onChange={(e) => handleLocalChange(e.target.value)}
              disabled={disabled}
              rows={4}
              className="font-mono text-sm"
            />
            {isDirty && (
              <Button type="button" size="sm" onClick={handleSave} disabled={disabled}>
                <Save className="h-4 w-4 mr-2" />
                Save
              </Button>
            )}
          </div>
        );

      case "number":
        return (
          <div className="flex items-center gap-2">
            <Input
              type="number"
              value={localValue}
              onChange={(e) => handleLocalChange(e.target.value)}
              disabled={disabled}
            />
            {isDirty && (
              <Button type="button" size="sm" onClick={handleSave} disabled={disabled}>
                <Save className="h-4 w-4 mr-2" />
                Save
              </Button>
            )}
          </div>
        );

      case "secret":
        return (
          <div className="flex items-center gap-2">
            <Input
              type={showSecret ? "text" : "password"}
              value={localValue}
              onChange={(e) => handleLocalChange(e.target.value)}
              disabled={disabled}
              className="font-mono flex-1"
            />
            <Button
              type="button"
              variant="ghost"
              size="icon"
              onClick={() => setShowSecret(!showSecret)}
              className="shrink-0"
            >
              {showSecret ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
            </Button>
            {isDirty && (
              <Button type="button" size="sm" onClick={handleSave} disabled={disabled}>
                <Save className="h-4 w-4 mr-2" />
                Save
              </Button>
            )}
          </div>
        );

      case "text":
      default:
        return (
          <div className="flex items-center gap-2">
            <Input
              type="text"
              value={localValue}
              onChange={(e) => handleLocalChange(e.target.value)}
              disabled={disabled}
              className="flex-1"
            />
            {isDirty && (
              <Button type="button" size="sm" onClick={handleSave} disabled={disabled}>
                <Save className="h-4 w-4 mr-2" />
                Save
              </Button>
            )}
          </div>
        );
    }
  };

  return (
    <div className="flex items-start gap-2">
      <div className="flex-1">{renderInput()}</div>
      {onReset && entry.defaultValue !== undefined && entry.value !== entry.defaultValue && (
        <Button
          type="button"
          variant="ghost"
          size="icon"
          onClick={onReset}
          title="Reset to default"
          className="shrink-0"
        >
          <RotateCcw className="h-4 w-4" />
        </Button>
      )}
    </div>
  );
}
