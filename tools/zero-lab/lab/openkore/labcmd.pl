package labcmd;
use strict;
use Encode qw(encode);
use Plugins;
use Globals;
use Log;
use Commands;
use Time::HiRes qw(time);

my $dir = $ENV{LABCMD_DIR};
my $log_hook;
Plugins::register('labcmd', 'lab command pump', sub { Log::delHook($log_hook) if defined $log_hook });

$log_hook = Log::addHook(sub {
	my ($type, $domain, $level, $cv, $msg) = @_;
	return unless defined $msg;
	open(my $f, '>>', "$dir/lab.log") or return;
	binmode($f);
	my $bytes = utf8::is_utf8($msg) ? encode('UTF-8', $msg) : $msg;
	printf $f "%.2f [%s]%s %s", time, ($domain // ''), (($type // '') =~ /^(warning|error)$/ ? "{$type}" : ''), $bytes;
	close $f;
});

# OpenKore searches the server's table subfolders of its own tables folder
# first, so names of Zero items are merged here once the tables are loaded.
Plugins::addHook('start3', sub {
	my $file = $ENV{LABCMD_ITEM_NAMES} or return;
	open(my $f, '<:encoding(UTF-8)', $file) or return;
	while (my $line = <$f>) {
		my ($id, $name, $slots) = split /#/, $line;
		next unless defined $slots && $id =~ /^\d+$/;
		$Globals::items_lut{$id} = $name;
		$Globals::itemSlotCount_lut{$id} = $slots;
	}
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
