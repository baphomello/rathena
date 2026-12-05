package SwStepInterruptProbe;

use strict;
use warnings;
use Globals qw($accountID $char $messageSender %spells);
use Log qw(message);
use Plugins;
use Utils ();

our $armed = 0;
our $holdAttacks = 0;
my ($hooks, $destination);

Plugins::register('swStepInterruptProbe', 'Local movement interruption probe', sub {
	Plugins::delHooks($hooks) if $hooks;
});

$hooks = Plugins::addHooks(
	['packet/character_moves', sub {
		return unless $armed && $char && $char->{pos} && $char->{pos_to};
		my ($from, $to) = @$char{qw(pos pos_to)};
		return if $from->{x} == $to->{x} && $from->{y} == $to->{y};
		return unless grep { ($_->{type} // 0) == 126 && ($_->{sourceID} // '') eq $accountID
			&& $_->{pos} && $_->{pos}{x} == $to->{x} && $_->{pos}{y} == $to->{y} } values %spells;
		$armed = 0;
		$holdAttacks = 0;
		$destination = { %$to };
		message sprintf("STEP_PROBE ACK from=%d,%d to=%d,%d\n",
			@{ $char->{pos} }{qw(x y)}, @{ $char->{pos_to} }{qw(x y)}), 'info';
		$messageSender->sendSkillUse(28, 1, $accountID);
		message "STEP_PROBE HEAL_SENT\n", 'info';
	}],
	['checkSelfCondition', sub {
		my $args = $_[1];
		$args->{return} = 0 if $holdAttacks && ($args->{prefix} // '') =~ /^attackSkillSlot_\d+$/;
	}],
	['AI_start', sub {
		return unless $destination && $char && Utils::actorFinishedMovement($char);
		my $position = $char->position;
		return unless $position->{x} == $destination->{x} && $position->{y} == $destination->{y};
		my $protected = scalar grep { ($_->{type} // 0) == 126 && ($_->{sourceID} // '') eq $accountID
			&& $_->{pos} && $_->{pos}{x} == $position->{x} && $_->{pos}{y} == $position->{y} } values %spells;
		message sprintf("STEP_PROBE ARRIVED at=%d,%d protected=%d\n", @$position{qw(x y)}, $protected ? 1 : 0), 'info';
		undef $destination;
	}],
);

1;
