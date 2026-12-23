# Merging Pull Requests

Before v1.0.0, merge once the checks are green. The `images` check lists the
critical vulnerabilities of every image in its summary and fails only for the
images everything depends on.

From v1.0.0 on, compare that summary with the one of the last run on `main`
before merging or turning on auto-merge. If a vulnerability is new, or affects
an image the pull request adds or updates:

1. Stop. Do not merge, and turn auto-merge off if it is on.
2. Comment on the pull request in detail: what each vulnerability is, what an
   attacker could do with it in this setup, whether the internet or only the
   tailnet reaches the service, and the choices (another version, switching the
   service off, waiting, or accepting it). Say what you could not find out.
3. Tell the user, with the link to that comment, and wait for the answer.

Never add to `.trivyignore.yaml` or loosen the check to get a pull request
merged.
