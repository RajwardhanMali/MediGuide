import { Link } from "react-router-dom";
import { Button } from "@/components/ui/button";
import {
  Heart,
  MessageSquare,
  Shield,
  Brain,
  FileText,
  Mic,
} from "lucide-react";
import { motion } from "framer-motion";
import heroImage from "@/assets/hero-medical.jpg";

const features = [
  {
    icon: Brain,
    title: "AI-Powered Diagnosis",
    desc: "Get intelligent medical insights powered by advanced AI models trained on medical data.",
  },
  {
    icon: MessageSquare,
    title: "Natural Conversations",
    desc: "Chat naturally about your symptoms — type, speak, or upload medical reports.",
  },
  {
    icon: Shield,
    title: "Private & Secure",
    desc: "Your medical data is encrypted and never shared. Complete confidentiality guaranteed.",
  },
  {
    icon: FileText,
    title: "Upload Reports",
    desc: "Attach lab reports, prescriptions, or medical images for more accurate analysis.",
  },
  {
    icon: Mic,
    title: "Voice Input",
    desc: "Speak your symptoms hands-free with built-in speech recognition.",
  },
  {
    icon: Heart,
    title: "Personalized Context",
    desc: "Your medical profile helps the AI give contextually relevant advice.",
  },
];

const fadeUp = {
  hidden: { opacity: 0, y: 30 },
  visible: (i: number) => ({
    opacity: 1,
    y: 0,
    transition: { delay: i * 0.1, duration: 0.5, ease: "easeOut" as const },
  }),
};

export default function Index() {
  return (
    <div className="min-h-screen bg-background">
      {/* Nav */}
      <nav className="fixed top-0 inset-x-0 z-50 glass">
        <div className="container flex items-center justify-between h-16">
          <Link to="/" className="flex items-center gap-2">
            <div className="p-1.5 rounded-lg gradient-hero">
              <Heart className="h-5 w-5 text-primary-foreground" />
            </div>
            <span className="font-display font-bold text-lg text-foreground">
              MEDIGUIDE AI
            </span>
          </Link>
          <div className="flex items-center gap-3">
            <Button variant="ghost" asChild>
              <Link to="/auth">Sign In</Link>
            </Button>
            <Button
              asChild
              className="gradient-hero text-primary-foreground border-0"
            >
              <Link to="/auth">Get Started</Link>
            </Button>
          </div>
        </div>
      </nav>

      {/* Hero */}
      <section className="pt-32 pb-20 px-4">
        <div className="container grid lg:grid-cols-2 gap-12 items-center">
          <motion.div
            initial={{ opacity: 0, x: -30 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.6 }}
          >
            <span className="inline-block px-4 py-1.5 rounded-full text-sm font-medium bg-accent text-accent-foreground mb-6">
              🩺 AI Medical Assistant
            </span>
            <h1 className="font-display text-5xl lg:text-6xl font-bold leading-tight text-foreground mb-6">
              Your Health, <span className="text-gradient">Understood</span>
              <br />
              by AI
            </h1>
            <p className="text-lg text-muted-foreground mb-8 max-w-lg">
              Describe your symptoms, upload reports, and get instant AI-powered
              medical insights. Personalized to your health profile.
            </p>
            <div className="flex gap-4">
              <Button
                size="lg"
                asChild
                className="gradient-hero text-primary-foreground border-0 h-12 px-8 text-base"
              >
                <Link to="/auth">Start Chatting Free</Link>
              </Button>
              <Button
                size="lg"
                variant="outline"
                className="h-12 px-8 text-base"
                asChild
              >
                <a href="#features">See Features</a>
              </Button>
            </div>
          </motion.div>
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.7, delay: 0.2 }}
          >
            <img
              src={heroImage}
              alt="Medical AI Illustration"
              className="rounded-2xl shadow-elevated w-full"
            />
          </motion.div>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="py-20 gradient-subtle">
        <div className="container">
          <div className="text-center mb-16">
            <h2 className="font-display text-3xl lg:text-4xl font-bold text-foreground mb-4">
              Everything You Need for Smart Health Insights
            </h2>
            <p className="text-muted-foreground text-lg max-w-2xl mx-auto">
              Powered by advanced AI with your complete medical context for
              accurate, personalized responses.
            </p>
          </div>
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {features.map((f, i) => (
              <motion.div
                key={f.title}
                custom={i}
                initial="hidden"
                whileInView="visible"
                viewport={{ once: true, margin: "-50px" }}
                variants={fadeUp}
                className="group p-6 rounded-xl bg-card shadow-card hover:shadow-elevated transition-all duration-300 border border-border/50"
              >
                <div className="p-3 rounded-lg gradient-hero w-fit mb-4 group-hover:scale-110 transition-transform">
                  <f.icon className="h-6 w-6 text-primary-foreground" />
                </div>
                <h3 className="font-display font-semibold text-lg text-foreground mb-2">
                  {f.title}
                </h3>
                <p className="text-muted-foreground text-sm leading-relaxed">
                  {f.desc}
                </p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="py-20">
        <div className="container">
          <div className="gradient-hero rounded-2xl p-12 text-center">
            <h2 className="font-display text-3xl lg:text-4xl font-bold text-primary-foreground mb-4">
              Ready to Take Control of Your Health?
            </h2>
            <p className="text-primary-foreground/80 text-lg mb-8 max-w-xl mx-auto">
              Join thousands who use MEDIGUIDE AI for quick, reliable medical
              insights.
            </p>
            <Button
              size="lg"
              variant="secondary"
              asChild
              className="h-12 px-8 text-base font-semibold"
            >
              <Link to="/auth">Get Started — It's Free</Link>
            </Button>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="py-8 border-t border-border">
        <div className="container flex items-center justify-between text-sm text-muted-foreground">
          <div className="flex items-center gap-2">
            <Heart className="h-4 w-4 text-primary" />
            <span className="font-display font-semibold">MEDIGUIDE AI</span>
          </div>
          <p>
            © 2026 MEDIGUIDE AI. Not a substitute for professional medical
            advice.
          </p>
        </div>
      </footer>
    </div>
  );
}
