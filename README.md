# Drafts (encrypted)

Work in progress for the article and its checklist, stored encrypted with GnuPG (symmetric, AES-256).
The key is not in this repository.

```sh
gpg --decrypt article.md.gpg > article.md
gpg --decrypt CHECKLIST.md.gpg > CHECKLIST.md
```

To re-encrypt after editing:

```sh
gpg --symmetric --cipher-algo AES256 -o article.md.gpg article.md
```
