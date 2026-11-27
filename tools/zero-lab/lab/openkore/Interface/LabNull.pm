package Interface::LabNull;
use strict;
use Interface;
use base qw(Interface);
use Time::HiRes qw(sleep);

sub new { binmode STDOUT; return bless {}, shift }
sub getInput { my ($self, $timeout) = @_; sleep($timeout) if $timeout && $timeout > 0; return undef }
sub writeOutput { my ($self, $type, $message, $domain) = @_; print STDOUT $message; STDOUT->flush }
sub title { my ($self, $title) = @_; return $title ? undef : $self->{title} }
1;
