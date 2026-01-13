export default function FeatureCard({ icon, title, description }) {
  return (
    <div className="rounded-xl border border-white/10 bg-white/5 p-4 text-left backdrop-blur-sm">
      <div className="mb-2 inline-flex rounded-lg bg-gradient-to-br from-blue-500/20 to-violet-500/20 p-2 text-violet-400">
        {icon}
      </div>
      <h3 className="mb-1 font-semibold text-white">{title}</h3>
      <p className="text-sm text-slate-400">{description}</p>
    </div>
  );
}
