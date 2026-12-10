import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from typing import Iterator, NamedTuple, Tuple

from tools.wpt.testfiles import get_git_cmd

here = os.path.dirname(__file__)
wpt_root = os.path.abspath(os.path.join(here, os.pardir, os.pardir))

# "epoch_threshold" is a safety margin. After this many seconds it is fine to
# assume that any tags are created and pushed.
EPOCH_THRESHOLD = 600


def calculate_cutoff_date(until: int, epoch: int, offset: int) -> int:
    return (((until - offset) // epoch) * epoch) + offset


def parse_epoch(string: str) -> int:
    UNIT_DICT = {"h": 3600, "d": 86400, "w": 604800}
    base = string[:-1]
    unit = string[-1:]
    if base.isdigit() and unit in UNIT_DICT:
        return int(base) * UNIT_DICT[unit]
    raise argparse.ArgumentTypeError('must be digits followed by h/d/w')


def parse_rfc3339(string: str) -> datetime:
    '''
    Parses an RFC 3339 date and time, which must include a timezone.
    '''
    # Python 3.9 and 3.10's fromisoformat doesn't accept a trailing "Z".
    if sys.version_info < (3, 11) and string.endswith("Z"):
        string = string[:-1] + "+00:00"
    try:
        until = datetime.fromisoformat(string)
    except ValueError:
        raise argparse.ArgumentTypeError('must be an RFC 3339 date and time, e.g. 2026-12-08T18:30:00Z')
    if until.tzinfo is None:
        raise argparse.ArgumentTypeError('must include a timezone, e.g. 2026-12-08T18:30:00Z')
    return until


def get_tagged_revisions(pattern: str) -> Iterator[Tuple[str, str, int]]:
    '''
    Iterates the tagged revisions as (tag name, commit sha, committer date) tuples.
    '''
    git = get_git_cmd(wpt_root)
    args = [
        pattern,
        '--sort=-committerdate',
        '--format=%(refname:lstrip=2) %(objectname) %(committerdate:raw)',
        '--count=100000'
    ]
    ref_list = git("for-each-ref", *args)  # type: ignore
    for line in ref_list.splitlines():
        if not line:
            continue
        tag, commit, date, _ = line.split(" ")
        date = int(date)
        yield tag, commit, date


class Revision(NamedTuple):
    commit: str
    # The epoch cutoff (Unix time) that the commit was picked for.
    boundary: int


def get_epoch_revisions(epoch: int, until: int, max_count: int) -> Iterator[Revision]:
    # Yields the revisions picked for each epoch boundary.
    # Set an offset to start to count the weekly epoch from
    # Monday 00:00:00. This is particularly important for the weekly epoch
    # because fix the start of the epoch to Monday. This offset is calculated
    # from Thursday, 1 January 1970 0:00:00 to Monday, 5 January 1970 0:00:00
    epoch_offset = 345600
    count = 0

    # Iterates the tagged revisions in descending order finding the more
    # recent commit still older than a "cutoff_date" value.
    # When a commit is found "cutoff_date" is set to a new value multiplier of
    # "epoch" but still below of the date of the current commit found.
    # This needed to deal with intervals where no candidates were found
    # for the current "epoch" and the next candidate found is yet below
    # the lower values of the interval (it is the case of J and I for the
    # interval between Wed and Tue, in the example). The algorithm fix
    # the next "cutoff_date" value based on the date value of the current one
    # skipping the intermediate values.
    # The loop ends once we reached the required number of revisions to return
    # or the are no more tagged revisions or the cutoff_date reach zero.
    #
    #   Fri   Sat   Sun   Mon   Tue   Wed   Thu   Fri   Sat
    #    |     |     |     |     |     |     |     |     |
    # -A---B-C---DEF---G---H--IJ----------K-----L-M----N--O--
    #                                                       ^
    #                                                      now
    # Expected result: N,M,K,J,H,G,F,C,A

    cutoff_date = calculate_cutoff_date(until, epoch, epoch_offset)
    for _, commit, date in get_tagged_revisions("refs/tags/merge_pr_*"):
        if count >= max_count:
            return
        if date < cutoff_date:
            yield Revision(commit, cutoff_date)
            count += 1
            cutoff_date = calculate_cutoff_date(date, epoch, epoch_offset)


def get_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--epoch",
                        default="1d",
                        type=parse_epoch,
                        help="regular interval of time selected to get the "
                             "tagged revisions. Valid values are digits "
                             "followed by h/d/w (e.x. 9h, 9d, 9w ...) where "
                             "the mimimun selectable interval is one hour "
                             "(1h)")
    parser.add_argument("--max-count",
                        default=1,
                        type=int,
                        help="maximum number of revisions to be returned by "
                             "the command")
    parser.add_argument("--until",
                        default=datetime.now(timezone.utc) - timedelta(seconds=EPOCH_THRESHOLD),
                        type=parse_rfc3339,
                        help="pick revisions as of this RFC 3339 date and time, "
                             "which must include a timezone (e.g. "
                             "2026-12-08T18:30:00Z). Defaults to 10 minutes ago.")
    parser.add_argument("--json",
                        dest="as_json",
                        action=argparse.BooleanOptionalAction,
                        default=False,
                        help="print one JSON object per line, {\"commit\", \"boundary\"}, "
                             "where boundary is the epoch cutoff (UTC) the commit was "
                             "picked for")
    return parser


def run_rev_list(*, epoch: int, until: datetime, max_count: int, as_json: bool) -> None:
    until_seconds = int(until.timestamp())
    for commit, boundary in get_epoch_revisions(epoch, until_seconds, max_count):
        if as_json:
            boundary_iso = datetime.fromtimestamp(boundary, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            print(json.dumps({"commit": commit, "boundary": boundary_iso}))
        else:
            print(commit)
