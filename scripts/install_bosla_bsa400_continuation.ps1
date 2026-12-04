# BSA400: explicitly authorized 4 Dec 2026; never restart old Yoga6/Dell scheduler.
# One new limited-user, no-Codex task for deterministic source-bound continuation.
[CmdletBinding()]
param([switch]$Install,[switch]$Status,[switch]$RunNow,[switch]$Remove)
$ErrorActionPreference='Stop'
$name='BoslaBSA400-NoCodex-Dell115'
if($env:COMPUTERNAME -ine 'DELL-115'){throw 'BSA400_OWNER_REQUESTED_DELL_ONLY_SCHEDULER'}
$repo=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$expected=Join-Path $env:USERPROFILE 'BoslaDevelopment\bsa400-executor-main'
if($repo -ine $expected){throw 'BSA400_CURRENT_PROTECTED_MAIN_EXECUTOR_REQUIRED'}
$authorization=Join-Path $repo 'docs\bosla_bsa400_owner_authorization.json'
if(!(Test-Path -LiteralPath $authorization)){throw 'BSA400_VERSIONED_AUTHORIZATION_REQUIRED'}
$a=Get-Content -LiteralPath $authorization -Raw | ConvertFrom-Json
if($a.taskName -cne $name -or $a.codexAllowed -ne $false -or
   $a.schedulerAuthorizedForThisOneTask -ne $true -or
   $a.newAIProviderCallsAllowed -ne $false -or
   $a.publicCoursePublicationAuthorized -ne $false){
    throw 'BSA400_EXACT_OWNER_AUTHORIZATION_CHANGED'
}
$python=(Get-Command python -ErrorAction Stop).Source
$arguments='-B -u -m scripts.bosla_bsa400_continuation_supervisor --once'
$script=Join-Path $repo 'scripts\bosla_bsa400_continuation_supervisor.py'
if(!(Test-Path -LiteralPath $script)){throw 'BSA400_NORMAL_DISPATCHER_MISSING'}
if($Remove){
    $old=Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
    if($old){
        if($old.State -eq 'Running'){Stop-ScheduledTask -TaskName $name}
        Unregister-ScheduledTask -TaskName $name -Confirm:$false
    }
    if(Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue){
        throw 'BSA400_TASK_REMOVAL_NOT_CONFIRMED'
    }
    'BSA400_TASK_REMOVED'
    exit 0
}
if($Install){
    if(Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue){
        throw 'BSA400_TASK_EXISTS_RECONCILE_WITH_STATUS'
    }
    if((git -C $repo status --porcelain)){
        throw 'BSA400_DIRTY_MAIN_SOURCE_NOT_SCHEDULED'
    }
    $head=(git -C $repo rev-parse HEAD).Trim()
    $remote=((git -C $repo ls-remote origin refs/heads/main) -split '\s+')[0]
    if($head -ne $remote -or $head -notmatch '^[a-f0-9]{40}$'){
        throw 'BSA400_LIVE_PROTECTED_MAIN_MISMATCH'
    }
    $taskAction=New-ScheduledTaskAction -Execute $python -Argument $arguments -WorkingDirectory $repo
    $identity=[Security.Principal.WindowsIdentity]::GetCurrent().Name
    $logon=New-ScheduledTaskTrigger -AtLogOn -User $identity
    $repeat=New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(2) -RepetitionInterval (New-TimeSpan -Minutes 15) -RepetitionDuration (New-TimeSpan -Days 3650)
    $settings=New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -StartWhenAvailable -RestartInterval (New-TimeSpan -Minutes 5) -RestartCount 2 -ExecutionTimeLimit (New-TimeSpan -Minutes 25) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
    $principal=New-ScheduledTaskPrincipal -UserId $identity -LogonType Interactive -RunLevel Limited
    $created=Register-ScheduledTask -TaskName $name -Action $taskAction -Trigger @($logon,$repeat) -Settings $settings -Principal $principal
    if(!$created){throw 'BSA400_NATIVE_TASK_REGISTRATION_FAILED'}
}
$task=Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
if(!$task){'BSA400_TASK_NOT_INSTALLED';exit 2}
if($task.Actions.Count -ne 1 -or
   $task.Actions[0].Execute -ine $python -or
   $task.Actions[0].Arguments -cne $arguments -or
   $task.Actions[0].WorkingDirectory -ine $repo -or
   @($task.Triggers).Count -ne 2 -or
   $task.Principal.RunLevel -ne 'Limited'){
    throw 'BSA400_NATIVE_TASK_ACTION_OR_LIMITED_OWNER_CHANGED'
}
if($RunNow){
    if($task.State -eq 'Disabled'){throw 'BSA400_REFUSE_DISABLED_TASK'}
    Start-ScheduledTask -TaskName $name
    Start-Sleep -Seconds 2
}
if($Install -or $Status -or $RunNow){
    $task=Get-ScheduledTask -TaskName $name
    $info=Get-ScheduledTaskInfo -TaskName $name
    [pscustomobject]@{
        status='BSA400_LIMITED_NO_CODEX_SCHEDULER_REGISTERED'
        name=$name
        state=$task.State.ToString()
        scheduledAction=$task.Actions[0].Arguments
        identity=$task.Principal.UserId
        triggerCount=@($task.Triggers).Count
        lastRun=$info.LastRunTime
        nextRun=$info.NextRunTime
        lastExit=$info.LastTaskResult
        newCodeAuthorStarted=$false
    } | ConvertTo-Json -Compress -Depth 5
}
