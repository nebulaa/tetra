import { getAiSettings, getAiStatus, getBackupSettings, getPlayer } from "../lib/api";
import FallbackForm from "../components/FallbackForm";
import Fold from "../components/Fold";
import ExportImport from "../components/ExportImport";
import { AiForm, BackupForm, DifficultyForm, NamesForm } from "../components/SettingsForms";

export const dynamic = "force-dynamic";
export const metadata = { title: "Settings" };

export default async function SettingsPage() {
  const [ai, status, backup, player] = await Promise.all([getAiSettings(), getAiStatus(), getBackupSettings(), getPlayer()]);

  return (
    <div className="mx-auto max-w-2xl">
      <h1 className="mb-4 page-title">Settings</h1>
      <Fold id="ai" group="settings" title="AI model" meta={status.available ? <span className="max-w-[12rem] truncate">{status.model || status.provider}</span> : <span className="text-amber-400">Not connected</span>}>
        {status.detail && <p className="mb-4 text-sm text-neutral-400">{status.detail}</p>}
        <AiForm initial={ai} />
        <div className="mt-8 border-t border-neutral-800 pt-6"><FallbackForm key={`${ai.provider} ${ai.model}`} initial={ai} /></div>
      </Fold>
      <Fold id="difficulty" group="settings" title="Tests" meta={<span className="capitalize">{player.difficulty}{player.interview && ", timed"}</span>}>
        <DifficultyForm initial={player.difficulty} interview={player.interview} />
      </Fold>
      <Fold id="names" group="settings" title="Names" meta={<span className="max-w-[12rem] truncate">{[player.names.character, player.names.tutor].filter(Boolean).join(", ")}</span>}>
        <NamesForm initial={player.names} />
      </Fold>
      <Fold id="backup" group="settings" title="Progress and backup" meta={backup.status.errors?.length ? <span className="text-red-400">Failed</span> : backup.local || backup.s3.enabled ? "On" : "Off"}>
        <div className="space-y-6">
          <ExportImport />
          <BackupForm initial={backup} />
        </div>
      </Fold>
    </div>
  );
}
