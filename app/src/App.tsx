import { useState, useEffect, useCallback, useRef } from "react";
import { Button } from "@/components/ui/button";
import { Slider } from "@/components/ui/slider";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Brain, Sword, BookOpen, TrendingUp, Activity,
  Sparkles, Eye, Pause, Play, User, Flame, Wind,
  Crown, Swords, BarChart3, Network, HeartPulse, Fingerprint
} from "lucide-react";
import "./App.css";

// ── Types ───────────────────────────────────────────────────────────

type Screen = "home" | "create" | "live" | "stats" | "knowledge";

interface OCEAN {
  openness: number;
  confidence: number;
  extraversion: number;
  agreeableness: number;
  neuroticism: number;
}

interface BattleRecord {
  id: number;
  opponent: string;
  opponent_style: string;
  won: boolean;
  turns: number;
  elo_change: number;
  move_used: string;
  reasoning: string;
}

interface KnowledgePattern {
  id: number;
  situation: string;
  action: string;
  outcome: string;
  confidence: number;
  times_used: number;
}

// ── Trait Config ────────────────────────────────────────────────────

const TRAIT_CONFIG = [
  { key: "openness", label: "Openness", icon: Sparkles, color: "#c084fc", desc: "Creative strategies & surprise moves" },
  { key: "confidence", label: "Confidence", icon: Crown, color: "#fbbf24", desc: "Trust in proven patterns" },
  { key: "extraversion", label: "Extraversion", icon: Flame, color: "#f87171", desc: "Aggressive vs defensive play" },
  { key: "agreeableness", label: "Agreeableness", icon: HeartPulse, color: "#4ade80", desc: "Follow meta vs rebel" },
  { key: "neuroticism", label: "Neuroticism", icon: Wind, color: "#a78bfa", desc: "Risk tolerance & calm" },
] as const;

const PLAYSTYLES: Record<string, OCEAN> = {
  aggressive:  { openness: 0.60, confidence: 0.50, extraversion: 0.90, agreeableness: 0.40, neuroticism: 0.20 },
  defensive:   { openness: 0.40, confidence: 0.60, extraversion: 0.20, agreeableness: 0.70, neuroticism: 0.15 },
  balanced:    { openness: 0.50, confidence: 0.50, extraversion: 0.50, agreeableness: 0.50, neuroticism: 0.20 },
  wildcard:    { openness: 0.90, confidence: 0.30, extraversion: 0.70, agreeableness: 0.20, neuroticism: 0.25 },
  disciplined: { openness: 0.30, confidence: 0.80, extraversion: 0.50, agreeableness: 0.80, neuroticism: 0.15 },
  rebel:       { openness: 0.80, confidence: 0.40, extraversion: 0.60, agreeableness: 0.20, neuroticism: 0.30 },
};

// ── Demo Data ───────────────────────────────────────────────────────

function generateDemoBattles(): BattleRecord[] {
  const opponents = ["Tank", "Shadow", "Bolt", "Mystic", "Storm", "Flare", "Frost", "Viper"];
  const styles = ["aggressive", "defensive", "wildcard", "disciplined", "balanced", "rebel"];
  const moves = ["Earthquake", "Draco Meteor", "Swords Dance", "U-turn", "Stealth Rock", "Fiery Dance", "Roost", "Knock Off"];
  const records: BattleRecord[] = [];
  let elo = 1000;
  for (let i = 0; i < 20; i++) {
    const won = Math.random() > 0.4;
    const change = won ? Math.floor(Math.random() * 20 + 10) : -Math.floor(Math.random() * 15 + 5);
    elo += change;
    records.push({
      id: i + 1,
      opponent: opponents[Math.floor(Math.random() * opponents.length)],
      opponent_style: styles[Math.floor(Math.random() * styles.length)],
      won,
      turns: Math.floor(Math.random() * 30 + 5),
      elo_change: change,
      move_used: moves[Math.floor(Math.random() * moves.length)],
      reasoning: won
        ? "High confidence in pattern. Executed boldly."
        : "Opponent adapted. Pattern confidence reduced.",
    });
  }
  return records;
}

function generateDemoKnowledge(): KnowledgePattern[] {
  return [
    { id: 1, situation: "Lead matchup: Dragon vs Fairy", action: "Switch to Steel resist", outcome: "win", confidence: 0.82, times_used: 12 },
    { id: 2, situation: "Opponent at low HP, bAIby faster", action: "Priority move to secure KO", outcome: "win", confidence: 0.91, times_used: 18 },
    { id: 3, situation: "Entry hazards on field, weak to them", action: "Use Rapid Spin/Defog", outcome: "win", confidence: 0.75, times_used: 8 },
    { id: 4, situation: "Opponent sets up stat boosts", action: "Attack immediately before too strong", outcome: "close_win", confidence: 0.63, times_used: 5 },
    { id: 5, situation: "Type disadvantage, full HP", action: "Switch to better matchup", outcome: "win", confidence: 0.88, times_used: 15 },
    { id: 6, situation: "Both at low HP, speed tie", action: "Go for high-power attack", outcome: "loss", confidence: 0.34, times_used: 4 },
    { id: 7, situation: "Opponent uses Protect twice", action: "Predict and use setup move", outcome: "win", confidence: 0.71, times_used: 7 },
    { id: 8, situation: "Weather advantage (Rain + Water move)", action: "Capitalize with boosted attack", outcome: "win", confidence: 0.85, times_used: 10 },
  ];
}

// ── Components ──────────────────────────────────────────────────────

function TraitBar({ label, value, color, icon: Icon, delay = 0 }: {
  label: string; value: number; color: string; icon: React.ElementType; delay?: number;
}) {
  const [width, setWidth] = useState(0);
  useEffect(() => {
    const t = setTimeout(() => setWidth(value * 100), 100 + delay);
    return () => clearTimeout(t);
  }, [value, delay]);

  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Icon size={14} style={{ color }} />
          <span className="text-xs font-medium text-muted-foreground uppercase tracking-wider">{label}</span>
        </div>
        <span className="text-sm font-bold font-mono" style={{ color }}>{value.toFixed(2)}</span>
      </div>
      <div className="h-2.5 rounded-full bg-secondary/60 overflow-hidden">
        <div
          className="h-full rounded-full trait-bar-fill"
          style={{ width: `${width}%`, backgroundColor: color, boxShadow: `0 0 8px ${color}40` }}
        />
      </div>
    </div>
  );
}

function OCEANDisplay({ ocean, compact = false }: { ocean: OCEAN; compact?: boolean }) {
  if (compact) {
    return (
      <div className="flex gap-3">
        {TRAIT_CONFIG.map(({ key, label, color }) => (
          <div key={key} className="text-center" title={`${label}: ${ocean[key as keyof OCEAN].toFixed(2)}`}>
            <span className="text-[10px] font-bold font-mono" style={{ color }}>{label[0]}</span>
            <span className="text-[10px] text-muted-foreground ml-0.5">{ocean[key as keyof OCEAN].toFixed(1)}</span>
          </div>
        ))}
      </div>
    );
  }
  return (
    <div className="space-y-3">
      {TRAIT_CONFIG.map(({ key, label, color, icon, desc }, i) => (
        <div key={key}>
          <TraitBar label={label} value={ocean[key as keyof OCEAN]} color={color} icon={icon} delay={i * 80} />
          <p className="text-[10px] text-muted-foreground/60 ml-5 mt-0.5">{desc}</p>
        </div>
      ))}
    </div>
  );
}

function PlaystyleBadge({ ocean }: { ocean: OCEAN }) {
  let label = "Balanced";
  let variant: "default" | "secondary" | "destructive" | "outline" = "secondary";

  if (ocean.openness > 0.7 && ocean.agreeableness < 0.4) {
    label = "Wildcard"; variant = "destructive";
  } else if (ocean.extraversion > 0.7) {
    label = "Aggressive"; variant = "destructive";
  } else if (ocean.extraversion < 0.35) {
    label = "Defensive"; variant = "default";
  } else if (ocean.openness > 0.7) {
    label = "Creative"; variant = "outline";
  } else if (ocean.agreeableness > 0.7 && ocean.confidence > 0.6) {
    label = "Disciplined"; variant = "secondary";
  }

  return <Badge variant={variant} className="text-xs px-2 py-0.5">{label}</Badge>;
}

// ── Screens ─────────────────────────────────────────────────────────

function HomeScreen({ onNavigate }: { onNavigate: (s: Screen) => void }) {
  return (
    <div className="min-h-screen bg-gradient-animate bg-grid">
      {/* Hero */}
      <div className="relative pt-20 pb-16 px-6 text-center">
        <div className="max-w-3xl mx-auto space-y-6 enter-anim">
          <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full glass text-xs text-cyan-400 mb-4">
            <Brain size={14} />
            <span>Puzzle Logic Powered</span>
          </div>
          <h1 className="text-5xl sm:text-6xl font-black tracking-tight">
            <span className="text-white">Your </span>
            <span className="text-transparent bg-clip-text bg-gradient-to-r from-cyan-400 to-blue-500">bAIby</span>
            <br />
            <span className="text-white">Pokemon Trainer</span>
          </h1>
          <p className="text-lg text-muted-foreground max-w-xl mx-auto leading-relaxed">
            Create an AI trainer with a unique personality. Watch it learn, grow,
            and discover new ways to use your favorite Pokemon — all on its own.
          </p>
          <div className="flex gap-4 justify-center pt-4">
            <Button
              size="lg"
              className="bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-white font-semibold px-8 h-12 text-base"
              onClick={() => onNavigate("create")}
            >
              <Sparkles size={18} className="mr-2" />
              Create Your bAIby
            </Button>
            <Button
              size="lg"
              variant="outline"
              className="h-12 px-6 text-base border-white/10 hover:bg-white/5"
              onClick={() => onNavigate("live")}
            >
              <Eye size={18} className="mr-2" />
              Watch Demo
            </Button>
          </div>
        </div>
      </div>

      {/* Feature Cards */}
      <div className="max-w-5xl mx-auto px-6 pb-20">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 stagger-children">
          {[
            { icon: Fingerprint, title: "Unique Personality", desc: "5-dimensional OCEAN-C profile shapes every decision your bAIby makes.", color: "#c084fc" },
            { icon: Brain, title: "Learns From Battles", desc: "Every win and loss updates its knowledge graph. It remembers what works.", color: "#fbbf24" },
            { icon: Swords, title: "Discovers New Tech", desc: "High Openness bAIbies invent unexpected strategies for your favorite Pokemon.", color: "#f87171" },
            { icon: TrendingUp, title: "Climbs The Ladder", desc: "Competes on real online ladders against human players. Elo reflects true skill.", color: "#4ade80" },
            { icon: Eye, title: "Stream Worthy", desc: "Watch your bAIby think in real-time. Perfect content for Twitch and YouTube.", color: "#22d3ee" },
            { icon: BookOpen, title: "Grows Over Time", desc: "Personality evolves. Confidence builds. Your bAIby becomes truly yours.", color: "#a78bfa" },
          ].map((f, i) => (
            <Card key={i} className="glass card-hover-glow border-0">
              <CardContent className="p-6 space-y-3">
                <div className="w-10 h-10 rounded-lg flex items-center justify-center" style={{ backgroundColor: `${f.color}15` }}>
                  <f.icon size={20} style={{ color: f.color }} />
                </div>
                <h3 className="font-semibold text-white">{f.title}</h3>
                <p className="text-sm text-muted-foreground leading-relaxed">{f.desc}</p>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>

      {/* How It Works */}
      <div className="max-w-4xl mx-auto px-6 pb-20">
        <h2 className="text-2xl font-bold text-center mb-8">How It Works</h2>
        <div className="grid grid-cols-1 sm:grid-cols-5 gap-4">
          {[
            { step: "1", label: "Choose Pokemon", desc: "Pick your favorites & movesets in-game" },
            { step: "2", label: "Set Personality", desc: "Adjust 5 OCEAN traits, 0-1" },
            { step: "3", label: "Connect", desc: "Link to Pokemon Showdown via LM Studio" },
            { step: "4", label: "Grind", desc: "bAIby plays ranked battles autonomously" },
            { step: "5", label: "Stream", desc: "Watch & share on Twitch/YouTube" },
          ].map((s, i) => (
            <div key={i} className="text-center space-y-2">
              <div className="w-10 h-10 rounded-full bg-gradient-to-br from-cyan-500/20 to-blue-500/20 border border-cyan-500/30 flex items-center justify-center mx-auto">
                <span className="text-sm font-bold text-cyan-400">{s.step}</span>
              </div>
              <p className="text-sm font-medium text-white">{s.label}</p>
              <p className="text-xs text-muted-foreground">{s.desc}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function CreateScreen({ onCreated }: { onCreated: (name: string, ocean: OCEAN) => void }) {
  const [name, setName] = useState("");
  const [selectedPreset, setSelectedPreset] = useState<string | null>(null);
  const [ocean, setOcean] = useState<OCEAN>({ openness: 0.50, confidence: 0.50, extraversion: 0.50, agreeableness: 0.50, neuroticism: 0.20 });

  const applyPreset = (preset: string) => {
    const p = PLAYSTYLES[preset];
    if (p) { setOcean({ ...p }); setSelectedPreset(preset); }
  };

  const updateTrait = (key: keyof OCEAN, val: number[]) => {
    setOcean(prev => ({ ...prev, [key]: val[0] }));
    setSelectedPreset(null);
  };

  const getDescription = () => {
    const parts: string[] = [];
    if (ocean.extraversion > 0.65) parts.push("Aggressive");
    else if (ocean.extraversion < 0.4) parts.push("Defensive");
    if (ocean.openness > 0.65 && ocean.agreeableness < 0.4) parts.push("Wildcard");
    else if (ocean.openness > 0.6) parts.push("Creative");
    if (ocean.agreeableness > 0.7) parts.push("Disciplined");
    if (ocean.neuroticism < 0.2) parts.push("Fearless");
    else if (ocean.neuroticism > 0.4) parts.push("Cautious");
    return parts.join(" / ") || "Balanced";
  };

  return (
    <div className="min-h-screen bg-gradient-animate pt-6 pb-20 px-6">
      <div className="max-w-4xl mx-auto">
        {/* Header */}
        <div className="text-center mb-8 enter-anim">
          <h1 className="text-3xl font-bold text-white mb-2">Create Your bAIby</h1>
          <p className="text-muted-foreground">Shape a unique personality that will guide your trainer's every decision.</p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
          {/* Left: Form */}
          <div className="lg:col-span-3 space-y-6">
            {/* Name */}
            <Card className="glass border-0">
              <CardContent className="p-6 space-y-4">
                <label className="text-sm font-medium text-white">Trainer Name</label>
                <Input
                  placeholder="e.g. TobeeeRi"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="h-12 bg-secondary/50 border-0 text-lg font-medium"
                />
              </CardContent>
            </Card>

            {/* Presets */}
            <Card className="glass border-0">
              <CardContent className="p-6 space-y-4">
                <label className="text-sm font-medium text-white">Start From Archetype</label>
                <div className="flex flex-wrap gap-2">
                  {Object.keys(PLAYSTYLES).map(preset => (
                    <Button
                      key={preset}
                      variant={selectedPreset === preset ? "default" : "outline"}
                      size="sm"
                      onClick={() => applyPreset(preset)}
                      className={selectedPreset === preset
                        ? "bg-cyan-500/20 text-cyan-400 border-cyan-500/40"
                        : "border-white/10 hover:bg-white/5"
                      }
                    >
                      {preset.charAt(0).toUpperCase() + preset.slice(1)}
                    </Button>
                  ))}
                </div>
              </CardContent>
            </Card>

            {/* Sliders */}
            <Card className="glass border-0">
              <CardContent className="p-6 space-y-6">
                {TRAIT_CONFIG.map(({ key, label, color, desc }) => (
                  <div key={key} className="space-y-3">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-semibold text-white">{label}</span>
                      </div>
                      <span className="text-sm font-bold font-mono" style={{ color }}>
                        {ocean[key as keyof OCEAN].toFixed(2)}
                      </span>
                    </div>
                    <Slider
                      value={[ocean[key as keyof OCEAN]]}
                      onValueChange={(val) => updateTrait(key as keyof OCEAN, val)}
                      min={0}
                      max={1}
                      step={0.01}
                      className="cursor-pointer"
                    />
                    <p className="text-xs text-muted-foreground">{desc}</p>
                  </div>
                ))}
              </CardContent>
            </Card>
          </div>

          {/* Right: Preview */}
          <div className="lg:col-span-2 space-y-4">
            <Card className="glass border-0 sticky top-6">
              <CardContent className="p-6 space-y-5">
                <div className="text-center">
                  <div className="w-20 h-20 rounded-2xl bg-gradient-to-br from-cyan-500/20 to-blue-500/20 border border-cyan-500/20 flex items-center justify-center mx-auto mb-3">
                    <Brain size={36} className="text-cyan-400" />
                  </div>
                  <h3 className="text-lg font-bold text-white">
                    {name || "Your bAIby"}
                  </h3>
                  <div className="mt-2 flex justify-center">
                    <PlaystyleBadge ocean={ocean} />
                  </div>
                  <p className="text-sm text-muted-foreground mt-2">{getDescription()}</p>
                </div>

                <div className="h-px bg-white/5" />

                <OCEANDisplay ocean={ocean} />

                <div className="h-px bg-white/5" />

                <Button
                  className="w-full h-11 bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-white font-semibold"
                  disabled={!name.trim()}
                  onClick={() => onCreated(name, ocean)}
                >
                  <Sparkles size={16} className="mr-2" />
                  Create bAIby
                </Button>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </div>
  );
}


function LiveScreen({ baibyName, ocean }: { baibyName: string; ocean: OCEAN }) {
  const [isRunning, setIsRunning] = useState(false);
  const [currentBattle, setCurrentBattle] = useState(1);
  const [elo, setElo] = useState(1000);
  const [wins, setWins] = useState(0);
  const [losses, setLosses] = useState(0);
  const [turn, setTurn] = useState(0);
  const [battleLog, setBattleLog] = useState<string[]>([]);
  const [thinking, setThinking] = useState("");
  const [currentMove, setCurrentMove] = useState("");
  const [hp1, setHp1] = useState(100);
  const [hp2, setHp2] = useState(100);
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const OPPONENTS = ["ShadowClaw", "BoltStorm", "MysticWave", "IronFist", "FlareDance", "FrostBite"];
  const MOVES = ["Earthquake", "Draco Meteor", "Swords Dance", "U-turn", "Stealth Rock", "Fiery Dance", "Roost", "Knock Off", "Ice Shard", "Close Combat"];

  const stopBattle = useCallback(() => {
    if (intervalRef.current) { clearInterval(intervalRef.current); intervalRef.current = null; }
    setIsRunning(false);
  }, []);

  const startBattle = useCallback(() => {
    if (isRunning) return;
    setIsRunning(true);
    setTurn(0);
    setHp1(100);
    setHp2(100);
    setBattleLog([`Battle ${currentBattle} started! ${baibyName} vs ${OPPONENTS[(currentBattle - 1) % OPPONENTS.length]}`]);

    let localTurn = 0;
    let localHp1 = 100;
    let localHp2 = 100;

    intervalRef.current = setInterval(() => {
      localTurn++;
      setTurn(localTurn);

      // Simulate thinking
      const thoughts = [
        `Analyzing type matchup... ${ocean.openness > 0.6 ? "Openness suggests a surprise play." : "Sticking to proven patterns."}`,
        `${ocean.confidence > 0.5 ? "High confidence — committing to the read." : "Low confidence — playing safe."}`,
        `${ocean.extraversion > 0.6 ? "Extraversion: pressing the attack!" : "Playing defensively, waiting for the right moment."}`,
        `Checking knowledge graph for similar situations...`,
        `${ocean.agreeableness < 0.4 ? "Low agreeableness — ignoring conventional wisdom." : "Following competitive best practices."}`,
        `${ocean.neuroticism < 0.25 ? "Neuroticism low — fearless execution." : "Managing risk carefully."}`,
      ];
      setThinking(thoughts[Math.floor(Math.random() * thoughts.length)]);

      // Simulate move
      const move = MOVES[Math.floor(Math.random() * MOVES.length)];
      setCurrentMove(move);

      // Simulate damage
      const dmg1 = Math.floor(Math.random() * 25 + 10);
      const dmg2 = Math.floor(Math.random() * 25 + 10);
      localHp1 = Math.max(0, localHp1 - dmg2);
      localHp2 = Math.max(0, localHp2 - dmg1);
      setHp1(localHp1);
      setHp2(localHp2);

      setBattleLog(prev => [...prev.slice(-6),
        `T${localTurn}: ${baibyName} used ${move} (${dmg1}dmg). HP: ${localHp1}% / ${localHp2}%`
      ]);

      if (localHp1 <= 0 || localHp2 <= 0 || localTurn >= 30) {
        stopBattle();
        const won = localHp2 <= 0 || (localTurn >= 30 && localHp1 > localHp2);
        const eloChange = won ? Math.floor(Math.random() * 15 + 8) : -Math.floor(Math.random() * 10 + 3);
        setElo(prev => prev + eloChange);
        if (won) setWins(w => w + 1); else setLosses(l => l + 1);
        setCurrentBattle(prev => prev + 1);
        setBattleLog(prev => [...prev, `--- ${won ? "VICTORY" : "DEFEAT"} --- Elo: ${elo + eloChange} (${eloChange > 0 ? "+" : ""}${eloChange})`]);
      }
    }, 1200);
  }, [isRunning, currentBattle, baibyName, ocean, elo, stopBattle]);

  useEffect(() => { return () => { if (intervalRef.current) clearInterval(intervalRef.current); }; }, []);

  const winRate = wins + losses > 0 ? (wins / (wins + losses) * 100).toFixed(1) : "0.0";

  return (
    <div className="min-h-screen bg-gradient-animate pt-6 pb-20 px-6">
      <div className="max-w-6xl mx-auto">
        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold text-white flex items-center gap-2">
              <Swords size={24} className="text-cyan-400" />
              Live Battle
            </h1>
            <p className="text-sm text-muted-foreground mt-1">
              {isRunning
                ? <span className="flex items-center gap-2"><span className="w-2 h-2 rounded-full bg-green-500 pulse-live inline-block" />Battle in progress...</span>
                : "Ready to battle"}
            </p>
          </div>
          <div className="flex gap-2">
            <Button variant="outline" size="sm" onClick={isRunning ? stopBattle : startBattle}
              className={isRunning ? "border-red-500/30 text-red-400 hover:bg-red-500/10" : "border-cyan-500/30 text-cyan-400 hover:bg-cyan-500/10"}>
              {isRunning ? <><Pause size={14} className="mr-1" /> Stop</> : <><Play size={14} className="mr-1" /> Start</>}
            </Button>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Battle View */}
          <div className="lg:col-span-2 space-y-4">
            {/* Battle Arena */}
            <Card className="glass border-0 overflow-hidden">
              <CardContent className="p-6">
                <div className="flex items-center justify-between mb-6">
                  {/* Player */}
                  <div className="text-center flex-1">
                    <div className="w-16 h-16 rounded-xl bg-gradient-to-br from-cyan-500/20 to-blue-500/20 border border-cyan-500/20 flex items-center justify-center mx-auto mb-2">
                      <Brain size={28} className="text-cyan-400" />
                    </div>
                    <p className="text-sm font-bold text-white">{baibyName}</p>
                    <div className="mt-2 w-full max-w-[180px] mx-auto">
                      <div className="h-3 rounded-full bg-secondary/60 overflow-hidden">
                        <div className="h-full rounded-full bg-gradient-to-r from-cyan-500 to-blue-500 transition-all duration-300"
                          style={{ width: `${hp1}%` }} />
                      </div>
                      <p className="text-xs text-muted-foreground mt-1">{hp1}% HP</p>
                    </div>
                  </div>

                  {/* VS */}
                  <div className="px-4">
                    <span className="text-2xl font-black text-muted-foreground/30">VS</span>
                    {turn > 0 && <p className="text-xs text-center text-muted-foreground mt-1">T{turn}</p>}
                  </div>

                  {/* Opponent */}
                  <div className="text-center flex-1">
                    <div className="w-16 h-16 rounded-xl bg-gradient-to-br from-red-500/20 to-orange-500/20 border border-red-500/20 flex items-center justify-center mx-auto mb-2">
                      <Sword size={28} className="text-red-400" />
                    </div>
                    <p className="text-sm font-bold text-white">{OPPONENTS[(currentBattle - 1) % OPPONENTS.length]}</p>
                    <div className="mt-2 w-full max-w-[180px] mx-auto">
                      <div className="h-3 rounded-full bg-secondary/60 overflow-hidden">
                        <div className="h-full rounded-full bg-gradient-to-r from-red-500 to-orange-500 transition-all duration-300"
                          style={{ width: `${hp2}%` }} />
                      </div>
                      <p className="text-xs text-muted-foreground mt-1">{hp2}% HP</p>
                    </div>
                  </div>
                </div>

                {/* Current Move */}
                {currentMove && (
                  <div className="text-center py-3 rounded-lg bg-white/5">
                    <p className="text-sm text-muted-foreground">Last Move</p>
                    <p className="text-lg font-bold text-cyan-400">{currentMove}</p>
                  </div>
                )}
              </CardContent>
            </Card>

            {/* Battle Log */}
            <Card className="glass border-0">
              <CardHeader className="pb-3">
                <CardTitle className="text-sm font-medium text-muted-foreground flex items-center gap-2">
                  <BookOpen size={14} /> Battle Log
                </CardTitle>
              </CardHeader>
              <CardContent className="pt-0">
                <div className="space-y-1.5 font-mono text-xs max-h-[200px] overflow-y-auto">
                  {battleLog.map((entry, i) => (
                    <p key={i} className={`${entry.includes("VICTORY") ? "text-green-400 font-bold" : entry.includes("DEFEAT") ? "text-red-400 font-bold" : "text-muted-foreground"}`}>
                      {entry}
                    </p>
                  ))}
                  {battleLog.length === 0 && <p className="text-muted-foreground/40 italic">Press Start to begin...</p>}
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Side Panel */}
          <div className="space-y-4">
            {/* Thinking Display */}
            <Card className="glass border-0">
              <CardHeader className="pb-3">
                <CardTitle className="text-sm font-medium flex items-center gap-2">
                  <Brain size={14} className="text-cyan-400" /> bAIby's Thoughts
                </CardTitle>
              </CardHeader>
              <CardContent className="pt-0">
                {thinking ? (
                  <p className="text-sm text-cyan-300/80 leading-relaxed italic">"{thinking}"</p>
                ) : (
                  <p className="text-sm text-muted-foreground/40 italic">Waiting for battle to start...</p>
                )}
              </CardContent>
            </Card>

            {/* Stats */}
            <Card className="glass border-0">
              <CardContent className="p-5 space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs text-muted-foreground">Elo Rating</span>
                  <span className="text-lg font-bold font-mono text-cyan-400">{elo}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-xs text-muted-foreground">Record</span>
                  <span className="text-sm font-mono">{wins}W / {losses}L</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-xs text-muted-foreground">Win Rate</span>
                  <span className="text-sm font-mono text-green-400">{winRate}%</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-xs text-muted-foreground">Battle</span>
                  <span className="text-sm font-mono">#{currentBattle}</span>
                </div>
              </CardContent>
            </Card>

            {/* Personality */}
            <Card className="glass border-0">
              <CardContent className="p-5 space-y-3">
                <p className="text-xs text-muted-foreground uppercase tracking-wider">Personality</p>
                <OCEANDisplay ocean={ocean} compact />
                <div className="pt-1">
                  <PlaystyleBadge ocean={ocean} />
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </div>
  );
}

function StatsScreen({ baibyName, ocean, battles }: { baibyName: string; ocean: OCEAN; battles: BattleRecord[] }) {
  const totalBattles = battles.length;
  const totalWins = battles.filter(b => b.won).length;
  const totalLosses = totalBattles - totalWins;
  const winRate = totalBattles > 0 ? ((totalWins / totalBattles) * 100).toFixed(1) : "0.0";
  const currentElo = 1000 + battles.reduce((sum, b) => sum + b.elo_change, 0);
  const bestElo = battles.reduce((max, _b, i) => {
    const elo = 1000 + battles.slice(0, i + 1).reduce((s, x) => s + x.elo_change, 0);
    return Math.max(max, elo);
  }, 1000);

  // Build Elo history
  const eloHistory: number[] = [1000];
  battles.forEach(b => eloHistory.push(eloHistory[eloHistory.length - 1] + b.elo_change));

  // Simple SVG sparkline
  const sparklinePoints = eloHistory.map((e, i) => {
    const x = (i / (eloHistory.length - 1)) * 300;
    const min = Math.min(...eloHistory) - 20;
    const max = Math.max(...eloHistory) + 20;
    const y = 80 - ((e - min) / (max - min)) * 80;
    return `${x},${y}`;
  }).join(" ");

  return (
    <div className="min-h-screen bg-gradient-animate pt-6 pb-20 px-6">
      <div className="max-w-5xl mx-auto">
        <h1 className="text-2xl font-bold text-white mb-6 flex items-center gap-2">
          <BarChart3 size={24} className="text-cyan-400" />
          {baibyName}'s Journey
        </h1>

        {/* Key Stats */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
          {[
            { label: "Elo Rating", value: currentElo, color: "#22d3ee", suffix: "" },
            { label: "Best Elo", value: bestElo, color: "#fbbf24", suffix: "" },
            { label: "Win Rate", value: winRate, color: "#4ade80", suffix: "%" },
            { label: "Battles", value: totalBattles, color: "#a78bfa", suffix: "" },
          ].map((stat, i) => (
            <Card key={i} className="glass border-0">
              <CardContent className="p-5 text-center">
                <p className="text-2xl font-black font-mono" style={{ color: stat.color }}>
                  {stat.value}{stat.suffix}
                </p>
                <p className="text-xs text-muted-foreground mt-1">{stat.label}</p>
              </CardContent>
            </Card>
          ))}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Elo Graph */}
          <Card className="glass border-0">
            <CardHeader>
              <CardTitle className="text-sm text-muted-foreground flex items-center gap-2">
                <TrendingUp size={14} /> Elo Progression
              </CardTitle>
            </CardHeader>
            <CardContent>
              <svg viewBox="0 0 300 100" className="w-full h-32">
                <defs>
                  <linearGradient id="eloGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#22d3ee" stopOpacity="0.3" />
                    <stop offset="100%" stopColor="#22d3ee" stopOpacity="0" />
                  </linearGradient>
                </defs>
                <polyline
                  points={sparklinePoints}
                  fill="none"
                  stroke="#22d3ee"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
                <polygon
                  points={`0,100 ${sparklinePoints} 300,100`}
                  fill="url(#eloGrad)"
                />
              </svg>
            </CardContent>
          </Card>

          {/* Win/Loss */}
          <Card className="glass border-0">
            <CardHeader>
              <CardTitle className="text-sm text-muted-foreground flex items-center gap-2">
                <Activity size={14} /> Performance
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center gap-4">
                <div className="flex-1">
                  <div className="flex justify-between text-xs mb-1">
                    <span className="text-green-400">Wins</span>
                    <span className="font-mono">{totalWins}</span>
                  </div>
                  <div className="h-2.5 rounded-full bg-secondary/60 overflow-hidden">
                    <div className="h-full bg-green-500 rounded-full transition-all"
                      style={{ width: totalBattles > 0 ? `${(totalWins / totalBattles) * 100}%` : "0%" }} />
                  </div>
                </div>
              </div>
              <div className="flex items-center gap-4">
                <div className="flex-1">
                  <div className="flex justify-between text-xs mb-1">
                    <span className="text-red-400">Losses</span>
                    <span className="font-mono">{totalLosses}</span>
                  </div>
                  <div className="h-2.5 rounded-full bg-secondary/60 overflow-hidden">
                    <div className="h-full bg-red-500 rounded-full transition-all"
                      style={{ width: totalBattles > 0 ? `${(totalLosses / totalBattles) * 100}%` : "0%" }} />
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Personality Radar */}
          <Card className="glass border-0">
            <CardHeader>
              <CardTitle className="text-sm text-muted-foreground">Current Personality</CardTitle>
            </CardHeader>
            <CardContent>
              <OCEANDisplay ocean={ocean} />
              <div className="mt-4 flex justify-center">
                <PlaystyleBadge ocean={ocean} />
              </div>
            </CardContent>
          </Card>

          {/* Recent Battles */}
          <Card className="glass border-0">
            <CardHeader>
              <CardTitle className="text-sm text-muted-foreground flex items-center gap-2">
                <Swords size={14} /> Recent Battles
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-2 max-h-[260px] overflow-y-auto">
                {[...battles].reverse().slice(0, 10).map(b => (
                  <div key={b.id} className="flex items-center justify-between py-1.5 px-2 rounded-md bg-white/[0.02]">
                    <div className="flex items-center gap-2">
                      <span className={`w-1.5 h-1.5 rounded-full ${b.won ? "bg-green-500" : "bg-red-500"}`} />
                      <span className="text-xs text-white">{b.opponent}</span>
                      <span className="text-[10px] text-muted-foreground">({b.turns}t)</span>
                    </div>
                    <span className={`text-xs font-mono font-bold ${b.elo_change > 0 ? "text-green-400" : "text-red-400"}`}>
                      {b.elo_change > 0 ? "+" : ""}{b.elo_change}
                    </span>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}

function KnowledgeScreen({ baibyName, patterns }: { baibyName: string; patterns: KnowledgePattern[] }) {
  const avgConf = patterns.length > 0 ? (patterns.reduce((s, p) => s + p.confidence, 0) / patterns.length) : 0;
  const wins = patterns.filter(p => p.outcome === "win").length;

  return (
    <div className="min-h-screen bg-gradient-animate pt-6 pb-20 px-6">
      <div className="max-w-5xl mx-auto">
        <h1 className="text-2xl font-bold text-white mb-6 flex items-center gap-2">
          <Network size={24} className="text-cyan-400" />
          {baibyName}'s Knowledge
        </h1>

        {/* Summary */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
          {[
            { label: "Total Patterns", value: patterns.length, color: "#22d3ee" },
            { label: "Avg Confidence", value: `${(avgConf * 100).toFixed(0)}%`, color: "#fbbf24" },
            { label: "Win Patterns", value: wins, color: "#4ade80" },
            { label: "Experiences", value: patterns.reduce((s, p) => s + p.times_used, 0), color: "#a78bfa" },
          ].map((s, i) => (
            <Card key={i} className="glass border-0">
              <CardContent className="p-5 text-center">
                <p className="text-2xl font-black font-mono" style={{ color: s.color }}>{s.value}</p>
                <p className="text-xs text-muted-foreground mt-1">{s.label}</p>
              </CardContent>
            </Card>
          ))}
        </div>

        {/* Patterns Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {patterns.map(p => (
            <Card key={p.id} className="glass border-0 card-hover-glow">
              <CardContent className="p-5 space-y-3">
                <div className="flex items-start justify-between">
                  <Badge variant={p.outcome === "win" ? "default" : "secondary"}
                    className={p.outcome === "win" ? "bg-green-500/20 text-green-400 border-green-500/30" : ""}>
                    {p.outcome}
                  </Badge>
                  <span className="text-xs text-muted-foreground font-mono">Used {p.times_used}x</span>
                </div>
                <div>
                  <p className="text-xs text-muted-foreground uppercase tracking-wider mb-1">Situation</p>
                  <p className="text-sm text-white">{p.situation}</p>
                </div>
                <div>
                  <p className="text-xs text-muted-foreground uppercase tracking-wider mb-1">Action</p>
                  <p className="text-sm text-cyan-300">{p.action}</p>
                </div>
                <div>
                  <div className="flex justify-between text-xs mb-1">
                    <span className="text-muted-foreground">Confidence</span>
                    <span className="font-mono" style={{ color: p.confidence > 0.7 ? "#4ade80" : p.confidence > 0.4 ? "#fbbf24" : "#f87171" }}>
                      {(p.confidence * 100).toFixed(0)}%
                    </span>
                  </div>
                  <div className="h-1.5 rounded-full bg-secondary/60 overflow-hidden">
                    <div className="h-full rounded-full transition-all"
                      style={{
                        width: `${p.confidence * 100}%`,
                        backgroundColor: p.confidence > 0.7 ? "#4ade80" : p.confidence > 0.4 ? "#fbbf24" : "#f87171"
                      }} />
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>

        {patterns.length === 0 && (
          <Card className="glass border-0 p-12 text-center">
            <Brain size={48} className="text-muted-foreground/20 mx-auto mb-4" />
            <p className="text-muted-foreground">No knowledge yet. Send your bAIby into battle!</p>
          </Card>
        )}
      </div>
    </div>
  );
}


// ── Main App ────────────────────────────────────────────────────────

export default function App() {
  const [screen, setScreen] = useState<Screen>("home");
  const [baibyName, setBaibyName] = useState("TobeeeRi");
  const [ocean, setOcean] = useState<OCEAN>({ openness: 0.85, confidence: 0.35, extraversion: 0.75, agreeableness: 0.15, neuroticism: 0.30 });
  const [battles] = useState<BattleRecord[]>(generateDemoBattles);
  const [knowledge] = useState<KnowledgePattern[]>(generateDemoKnowledge);

  const handleCreated = (name: string, o: OCEAN) => {
    setBaibyName(name);
    setOcean(o);
    setScreen("live");
  };

  const navItems: { screen: Screen; label: string; icon: React.ElementType }[] = [
    { screen: "home", label: "Home", icon: Sparkles },
    { screen: "create", label: "Create", icon: User },
    { screen: "live", label: "Battle", icon: Swords },
    { screen: "stats", label: "Stats", icon: BarChart3 },
    { screen: "knowledge", label: "Knowledge", icon: Network },
  ];

  return (
    <div className="min-h-screen bg-[hsl(230,20%,4%)] text-foreground">
      {/* Navigation Bar */}
      <nav className="fixed top-0 left-0 right-0 z-50 glass border-b border-white/5">
        <div className="max-w-6xl mx-auto px-4 h-14 flex items-center justify-between">
          {/* Logo */}
          <button onClick={() => setScreen("home")} className="flex items-center gap-2 hover:opacity-80 transition-opacity">
            <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-cyan-500 to-blue-600 flex items-center justify-center">
              <Brain size={16} className="text-white" />
            </div>
            <span className="font-bold text-white text-sm hidden sm:block">bAIby Trainer</span>
          </button>

          {/* Nav Items */}
          <div className="flex items-center gap-1">
            {navItems.map(item => (
              <button
                key={item.screen}
                onClick={() => setScreen(item.screen)}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition-all ${
                  screen === item.screen
                    ? "bg-cyan-500/15 text-cyan-400"
                    : "text-muted-foreground hover:text-white hover:bg-white/5"
                }`}
              >
                <item.icon size={14} />
                <span className="hidden sm:inline">{item.label}</span>
              </button>
            ))}
          </div>

          {/* Active bAIby */}
          {baibyName && (
            <div className="hidden md:flex items-center gap-2">
              <div className="w-6 h-6 rounded-full bg-gradient-to-br from-purple-500/20 to-cyan-500/20 border border-purple-500/20 flex items-center justify-center">
                <Brain size={12} className="text-purple-400" />
              </div>
              <div className="text-right">
                <p className="text-xs font-medium text-white leading-tight">{baibyName}</p>
                <OCEANDisplay ocean={ocean} compact />
              </div>
            </div>
          )}
        </div>
      </nav>

      {/* Spacer for fixed nav */}
      <div className="h-14" />

      {/* Screen Content */}
      {screen === "home" && <HomeScreen onNavigate={setScreen} />}
      {screen === "create" && <CreateScreen onCreated={handleCreated} />}
      {screen === "live" && <LiveScreen baibyName={baibyName} ocean={ocean} />}
      {screen === "stats" && <StatsScreen baibyName={baibyName} ocean={ocean} battles={battles} />}
      {screen === "knowledge" && <KnowledgeScreen baibyName={baibyName} patterns={knowledge} />}
    </div>
  );
}
