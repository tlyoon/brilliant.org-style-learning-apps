# BSA382: distinct Dell-115 non-Codex Bosla unattended deterministic controller.
# Never install/call the old Yoga6 Codex worker, never merge public main.
[CmdletBinding()]
param([switch]$Install,[switch]$Status,[switch]$RunNow,[switch]$Remove,[switch]$Upgrade)
$ErrorActionPreference='Stop'
$taskName='BoslaPersistentDevelopment-Dell115-NoCodex'
# BSA394 restart remains MANUAL. The user explicitly removed all Bosla
# scheduled workers on 4 December. No legacy installer flag can revive them.
$stopMarker=Join-Path $env:LOCALAPPDATA 'Microvid\BoslaDell115NoCodex\DEVELOPMENT_SUSPENDED_BY_USER_20261204.json'
if(($Install -or $Upgrade -or $RunNow) -and (Test-Path -LiteralPath $stopMarker)){
    throw 'BSA394_UNATTENDED_SCHEDULER_RESTART_NOT_REAUTHORIZED'
}
if($env:COMPUTERNAME -ine 'DELL-115'){throw 'BSA382_WRONG_OWNER_PC'}
$repo=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$expected=(Join-Path $env:USERPROFILE 'BoslaDevelopment\repo')
if($repo -ine $expected){throw 'BSA382_EXPECTED_CLEAN_LOCAL_GIT_ROOT_REQUIRED'}
$python=(Get-Command python -ErrorAction Stop).Source
if(-not (Test-Path $python)){throw 'BSA382_PYTHON_NOT_AVAILABLE'}
$controller=Join-Path $repo 'scripts\bosla_dell115_no_codex_controller.py'
$repairRunner=Join-Path $repo 'scripts\bosla_dell115_recovery_runner.py'
$oldArgs='-B -m scripts.bosla_dell115_no_codex_controller --once'
$newArgs='-B -m scripts.bosla_dell115_recovery_runner'
if(($Upgrade -or $Install) -and -not (Test-Path $repairRunner)){throw 'BSA384_REVIEWED_REPAIR_RUNNER_MISSING'}
if(-not (Test-Path $controller)){throw 'BSA382_NO_CODEX_MODULE_MISSING'}
$rootTask='BoslaPersistentDevelopment-Yoga6'
if(Get-ScheduledTask -TaskName $rootTask -ErrorAction SilentlyContinue) {
    throw 'BSA382_HISTORIC_YOGA6_TASK_NOT_ALLOWED_ON_DELL'
}
if($Remove){
    $task=Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
    if($task){
        if($task.State -eq 'Running'){Stop-ScheduledTask -TaskName $taskName}
        Unregister-ScheduledTask -TaskName $taskName -Confirm:$false
    }
    if(Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue){
        throw 'BSA382_TASK_REMOVAL_FAILED'
    }
    'BSA382_DELL_TASK_REMOVED'
    exit 0
}
if($Install){
    if(Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue){
        throw 'BSA382_TASK_ALREADY_EXISTS_USE_STATUS'
    }
    $action=New-ScheduledTaskAction -Execute $python -Argument $newArgs -WorkingDirectory $repo
    $identity=[Security.Principal.WindowsIdentity]::GetCurrent().Name
    $logon=New-ScheduledTaskTrigger -AtLogOn -User $identity
    $repeat=New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(2) -RepetitionInterval (New-TimeSpan -Minutes 15) -RepetitionDuration (New-TimeSpan -Days 3650)
    $settings=New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -StartWhenAvailable -RestartInterval (New-TimeSpan -Minutes 5) -RestartCount 2 -ExecutionTimeLimit (New-TimeSpan -Minutes 35) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
    $principal=New-ScheduledTaskPrincipal -UserId $identity -LogonType Interactive -RunLevel Limited
    $registered=Register-ScheduledTask -TaskName $taskName -Action $action -Trigger @($logon,$repeat) -Settings $settings -Principal $principal
    if(-not $registered){throw 'BSA382_TASK_REGISTER_FAILED'}
    "BSA382_DELL_TASK_INSTALLED=$($registered.TaskName)"
}
$task=Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
if(-not $task){'BSA382_DELL_TASK_NOT_INSTALLED';exit 2}
if($task.Actions.Count -ne 1 -or
    $task.Actions[0].Execute -ine $python -or
    $task.Actions[0].Arguments -cnotin @($oldArgs,$newArgs) -or
    $task.Actions[0].WorkingDirectory -ine $repo -or
    @($task.Triggers).Count -lt 2){
        throw 'BSA382_DELL_TASK_IDENTITY_OR_ACTION_CHANGED'
}
if($Upgrade){
    if($task.Actions[0].Arguments -cne $oldArgs -and
        $task.Actions[0].Arguments -cne $newArgs){
        throw 'BSA384_UNEXPECTED_PRIOR_EXECUTABLE_ACTION'
    }
    if($task.State -eq 'Running'){throw 'BSA384_OWNER_CYCLE_ACTIVE_RETRY_UPGRADE'}
    $head=(git -C $repo rev-parse HEAD).Trim()
    if($head -notmatch '^[a-f0-9]{40}$' -or
        (git -C $repo branch --show-current).Trim() -cne 'feature/bsa237-v16-pr-security-a11y' -or
        (git -C $repo status --porcelain)){
        throw 'BSA384_CLEAN_EXACT_DEVELOPMENT_HEAD_REQUIRED'
    }
    $action=New-ScheduledTaskAction -Execute $python -Argument $newArgs -WorkingDirectory $repo
    $result=Set-ScheduledTask -TaskName $taskName -Action $action
    if(-not $result){throw 'BSA384_TASK_ACTION_UPGRADE_FAILED'}
    $task=Get-ScheduledTask -TaskName $taskName -ErrorAction Stop
    if($task.Actions[0].Arguments -cne $newArgs){
        throw 'BSA384_TASK_UPGRADE_READBACK_DIVERGED'
    }
    'BSA384_CONTROLLER_AUTOREPAIR_TASK_UPGRADED'
}
if($RunNow){
    if($task.State -eq 'Disabled'){throw 'BSA382_REFUSE_START_DISABLED_TASK'}
    Start-ScheduledTask -TaskName $taskName
}
if($Status -or $Install -or $RunNow -or $Upgrade){
    $info=Get-ScheduledTaskInfo -TaskName $taskName
    "TASK=$($task.TaskName) STATE=$($task.State) LAST=$($info.LastRunTime) NEXT=$($info.NextRunTime) RESULT=$($info.LastTaskResult)"
    "ACTION=$($task.Actions[0].Execute) $($task.Actions[0].Arguments)"
    "WORKDIR=$($task.Actions[0].WorkingDirectory)"
}
