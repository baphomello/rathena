package labcmd;
use strict;
use Plugins;
use Globals;
use Log;
use Commands;
use Time::HiRes qw(time);

my $dir = $ENV{LABCMD_DIR};
Plugins::register('labcmd', 'lab command pump', sub {});

Log::addHook(sub {
	my ($type, $domain, $level, $cv, $msg) = @_;
	return unless defined $msg;
	open(my $f, '>>', "$dir/lab.log") or return;
	binmode($f);
	printf $f "%.2f [%s]%s %s", time, ($domain // ''), (($type // '') =~ /^(warning|error)$/ ? "{$type}" : ''), $msg;
	close $f;
});

my $announced;

Plugins::addHook('mainLoop_pre', sub {
	if (!$announced && $Globals::conState == 5 && $Globals::char) { $announced = 1; open(my $o, '>>', "$dir/lab.log"); printf $o "%.2f [LABCMD] LABCMD_INGAME name=%s\n", time, ($Globals::char ? $Globals::char->{name} : ''); close $o }
	return unless -e "$dir/cmd.txt";
	open(my $f, '<', "$dir/cmd.txt") or return;
	my @lines = <$f>;
	close $f;
	unlink "$dir/cmd.txt";
	for my $line (@lines) {
		$line =~ s/[\r\n]+$//;
		next unless length $line;
		open(my $o, '>>', "$dir/lab.log"); printf $o "%.2f [LABCMD] %s\n", time, $line; close $o;
		Commands::run($line);
	}
});

1;
