# Watchtower

Watchtower looks for newer images once a day and restarts containers with
them. It is included because many home labs use it, and it is off for two
reasons.

- **It needs the Docker socket.** Whoever controls that socket is root on the
  server. No other application here may have it
  ([rules](../../../docs/ADDING-SERVICES.md)), so a hole in Watchtower would be
  a hole in everything.
- **It has nothing to update here.** Every image in this repository is pinned
  to one exact build (`tag@sha256:...`). Updates arrive as pull requests that
  you read, test and deploy ([updates](../../../docs/UPDATES.md)).

It is of use only for containers you run next to Infraflow with a moving tag
such as `latest`. Give those the label
`com.centurylinklabs.watchtower.enable=true`; it leaves everything else alone,
and waits until a new image has been out for a week.

To use it, set `applications.watchtower: true` in `labs/server-1/lab.yml` and
run `make deploy LAB=server-1`.

The original project is no longer maintained. This is
[the maintained continuation](https://github.com/nicholas-fedor/watchtower).
