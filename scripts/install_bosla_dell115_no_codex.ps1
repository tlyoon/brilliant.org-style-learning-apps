# BSA382: distinct Dell-115 non-Codex Bosla unattended deterministic controller.
# Never install/call the old Yoga6 Codex worker, never merge public main.
[CmdletBinding()]
param([switch]$Install,[switch]$Status,[switch]$RunNow,[switch]$Remove)
$ErrorActionPreference='Stop'
$taskName='BoslaPersistentDevelopment-Dell115-NoCodex'
if($env:COMPUTERNAME -ine 'DELL-115'){throw 'BSA382_WRONG_OWNER_PC'}
$repo=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$expected=(Join-Path $env:USERPROFILE 'BoslaDevelopment\repo')
if($repo -ine $expected){throw 'BSA382_EXPECTED_CLEAN_LOCAL_GIT_ROOT_REQUIRED'}
$python=(Get-Command python -ErrorAction Stop).Source
if(-not (Test-Path $python)){throw 'BSA382_PYTHON_NOT_AVAILABLE'}
$controller=Join-Path $repo 'scripts\bosla_dell115_no_codex_controller.py'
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
    $action=New-ScheduledTaskAction -Execute $python -Argument '-B -m scripts.bosla_dell115_no_codex_controller --once' -WorkingDirectory $repo
    $identity=[Security.Principal.WindowsIdentity]::GetCurrent().Name
    $logon=New-ScheduledTaskTrigger -AtLogOn -User $identity
    $repeat=New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(2) -RepetitionInterval (New-TimeSpan -Minutes 15) -RepetitionDuration (New-TimeSpan -Days 3650)
    $settings=New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -StartWhenAvailable -RestartInterval (New-TimeSpan -Minutes 5) -RestartCount 2 -ExecutionTimeLimit (New-TimeSpan -Minutes 12) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
    $principal=New-ScheduledTaskPrincipal -UserId $identity -LogonType Interactive -RunLevel Limited
    $registered=Register-ScheduledTask -TaskName $taskName -Action $action -Trigger @($logon,$repeat) -Settings $settings -Principal $principal
    if(-not $registered){throw 'BSA382_TASK_REGISTER_FAILED'}
    "BSA382_DELL_TASK_INSTALLED=$($registered.TaskName)"
}
$task=Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
if(-not $task){'BSA382_DELL_TASK_NOT_INSTALLED';exit 2}
if($task.Actions.Count -ne 1 -or
    $task.Actions[0].Execute -ine $python -or
    $task.Actions[0].Arguments -cne '-B -m scripts.bosla_dell115_no_codex_controller --once' -or
    $task.Actions[0].WorkingDirectory -ine $repo -or
    @($task.Triggers).Count -lt 2){
        throw 'BSA382_DELL_TASK_IDENTITY_OR_ACTION_CHANGED'
}
if($RunNow){
    if($task.State -eq 'Disabled'){throw 'BSA382_REFUSE_START_DISABLED_TASK'}
    Start-ScheduledTask -TaskName $taskName
}
if($Status -or $Install -or $RunNow){
    $info=Get-ScheduledTaskInfo -TaskName $taskName
    "TASK=$($task.TaskName) STATE=$($task.State) LAST=$($info.LastRunTime) NEXT=$($info.NextRunTime) RESULT=$($info.LastTaskResult)"
    "ACTION=$($task.Actions[0].Execute) $($task.Actions[0].Arguments)"
    "WORKDIR=$($task.Actions[0].WorkingDirectory)"
}
