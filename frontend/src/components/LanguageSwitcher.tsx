import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Check, Languages } from "lucide-react";
import { toast } from "sonner";

const LANGUAGES = [
  { code: "en", label: "English" },
  { code: "es", label: "Spanish" },
  { code: "fr", label: "French" },
  { code: "de", label: "German" },
  { code: "hi", label: "Hindi" },
  { code: "ar", label: "Arabic" },
];

declare global {
  interface Window {
    google: any;
    googleTranslateElementInit?: () => void;
  }
}

export function LanguageSwitcher() {
  const [activeLang, setActiveLang] = useState("en");
  const [translatorReady, setTranslatorReady] = useState(false);

  useEffect(() => {
    if (typeof window === "undefined") return;

    let pollTimer: ReturnType<typeof setInterval> | null = null;
    let failSafeTimer: ReturnType<typeof setTimeout> | null = null;

    const waitForCombo = () => {
      pollTimer = setInterval(() => {
        const combo = document.querySelector(".goog-te-combo");
        if (combo) {
          setTranslatorReady(true);
          if (pollTimer) clearInterval(pollTimer);
          if (failSafeTimer) clearTimeout(failSafeTimer);
        }
      }, 200);

      failSafeTimer = setTimeout(() => {
        if (pollTimer) clearInterval(pollTimer);
      }, 10000);
    };

    const init = () => {
      if (!window.google?.translate?.TranslateElement) return;
      if (!document.getElementById("google_translate_element")) return;

      new window.google.translate.TranslateElement(
        {
          pageLanguage: "en",
          autoDisplay: false,
          includedLanguages: LANGUAGES.map((item) => item.code).join(","),
          layout: window.google.translate.TranslateElement.InlineLayout.SIMPLE,
        },
        "google_translate_element",
      );
      waitForCombo();
    };

    if (window.google?.translate?.TranslateElement) {
      init();
      return () => {
        if (pollTimer) clearInterval(pollTimer);
        if (failSafeTimer) clearTimeout(failSafeTimer);
      };
    }

    window.googleTranslateElementInit = init;
    const existingScript = document.getElementById("google-translate-script");
    if (existingScript) {
      waitForCombo();
      return () => {
        if (pollTimer) clearInterval(pollTimer);
        if (failSafeTimer) clearTimeout(failSafeTimer);
      };
    }

    const script = document.createElement("script");
    script.id = "google-translate-script";
    script.src = "https://translate.google.com/translate_a/element.js?cb=googleTranslateElementInit";
    script.async = true;
    script.onload = waitForCombo;
    script.onerror = () => toast.error("Failed to load translation service");
    document.body.appendChild(script);

    return () => {
      if (pollTimer) clearInterval(pollTimer);
      if (failSafeTimer) clearTimeout(failSafeTimer);
    };
  }, []);

  const setGoogTransCookie = (targetLanguage: string) => {
    const value = `/en/${targetLanguage}`;
    const maxAge = 60 * 60 * 24 * 30;
    document.cookie = `googtrans=${value};path=/;max-age=${maxAge}`;

    const host = window.location.hostname;
    const hostParts = host.split(".");
    if (hostParts.length >= 2) {
      const baseDomain = hostParts.slice(-2).join(".");
      document.cookie = `googtrans=${value};domain=.${baseDomain};path=/;max-age=${maxAge}`;
    }
  };

  const clearGoogTransCookie = () => {
    document.cookie = "googtrans=;path=/;max-age=0";
    const host = window.location.hostname;
    const hostParts = host.split(".");
    if (hostParts.length >= 2) {
      const baseDomain = hostParts.slice(-2).join(".");
      document.cookie = `googtrans=;domain=.${baseDomain};path=/;max-age=0`;
    }
  };

  const handleSelectLanguage = (targetLanguage: string) => {
    const select = document.querySelector<HTMLSelectElement>(".goog-te-combo");

    if (targetLanguage === "en") {
      setActiveLang("en");
      clearGoogTransCookie();
      if (select) {
        select.value = "";
        select.dispatchEvent(new Event("change"));
        return;
      }
      window.location.reload();
      return;
    }

    if (select) {
      select.value = targetLanguage;
      select.dispatchEvent(new Event("change"));
      setActiveLang(targetLanguage);
      return;
    }

    setGoogTransCookie(targetLanguage);
    setActiveLang(targetLanguage);
    toast.message("Applying selected language...");
    window.location.reload();
  };

  return (
    <div className="fixed right-4 top-4 z-50 flex items-center gap-2">
      <div
        id="google_translate_element"
        aria-hidden="true"
        className="pointer-events-none absolute -left-[9999px] top-0 h-0 w-0 overflow-hidden"
      />
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <Button
            variant="secondary"
            size="sm"
            aria-busy={!translatorReady}
            className="shadow-sm border border-border gap-2"
          >
            <Languages className="h-4 w-4" />
            {translatorReady ? "Language" : "Language..."}
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent align="end" className="w-44">
          {LANGUAGES.map((language) => (
            <DropdownMenuItem
              key={language.code}
              onClick={() => handleSelectLanguage(language.code)}
              className="flex items-center justify-between"
            >
              <span>{language.label}</span>
              {language.code === activeLang && <Check className="h-3.5 w-3.5 text-muted-foreground" />}
            </DropdownMenuItem>
          ))}
        </DropdownMenuContent>
      </DropdownMenu>
    </div>
  );
}
