# Changelog

## [6.16.1](https://github.com/renalreg/ukrdc-fastapi/compare/v6.16.0...v6.16.1) (2026-12-25)


### Bug Fixes

* **UK-516:** make results list order deterministic ([#1439](https://github.com/renalreg/ukrdc-fastapi/issues/1439)) ([6a2c909](https://github.com/renalreg/ukrdc-fastapi/commit/6a2c9099a09a7df95dd5017c7e1098d5b32a9688))

## [6.16.0](https://github.com/renalreg/ukrdc-fastapi/compare/v6.15.1...v6.16.0) (2026-12-08)


### Features

* **UK-395:** filter patient record messages by feed ([#1432](https://github.com/renalreg/ukrdc-fastapi/issues/1432)) ([9dbf51e](https://github.com/renalreg/ukrdc-fastapi/commit/9dbf51e2613403867b511578b2b390fbe6cb0212))

## [6.15.1](https://github.com/renalreg/ukrdc-fastapi/compare/v6.15.0...v6.15.1) (2026-11-25)


### Bug Fixes

* **UK-480:** Fix search record permissions ([#1417](https://github.com/renalreg/ukrdc-fastapi/issues/1417)) ([73629be](https://github.com/renalreg/ukrdc-fastapi/commit/73629be15af980ab6c1a04b54a09576e34c0417c))

## [6.15.0](https://github.com/renalreg/ukrdc-fastapi/compare/v6.14.0...v6.15.0) (2026-11-17)


### Features

* **UK-410:** add facility type to facility list and detail responses ([#1408](https://github.com/renalreg/ukrdc-fastapi/issues/1408)) ([60d760a](https://github.com/renalreg/ukrdc-fastapi/commit/60d760ae91041c4d05f69bdfee61c4ada86bf88b))

## [6.14.0](https://github.com/renalreg/ukrdc-fastapi/compare/v6.13.1...v6.14.0) (2026-11-06)


### Features

* **UK-247:** Add trend endpoints for patient results and observations ([#1397](https://github.com/renalreg/ukrdc-fastapi/issues/1397)) ([4f39e39](https://github.com/renalreg/ukrdc-fastapi/commit/4f39e3909b63f5437560035e689cb9886074f94f))


### Bug Fixes

* update deprecated .distinct() to .distinct_on() ([#1401](https://github.com/renalreg/ukrdc-fastapi/issues/1401)) ([d4ca4a8](https://github.com/renalreg/ukrdc-fastapi/commit/d4ca4a8bc2604fa7c4a348a2a63c7ab9dcb7d2f4))

## [6.13.1](https://github.com/renalreg/ukrdc-fastapi/compare/v6.13.0...v6.13.1) (2026-11-04)


### Bug Fixes

* **tests:** fixed tests with correct params ([631bab8](https://github.com/renalreg/ukrdc-fastapi/commit/631bab88ee77673afdc69236906e17cf31c08ef3))

## [6.13.0](https://github.com/renalreg/ukrdc-fastapi/compare/v6.12.1...v6.13.0) (2026-11-04)


### Features

* **UK-453:** moved errors db query up, rather than being nested ([#1398](https://github.com/renalreg/ukrdc-fastapi/issues/1398)) ([5c3de67](https://github.com/renalreg/ukrdc-fastapi/commit/5c3de67698ec76739477ead0b91c719d41a43b17))


### Bug Fixes

* fixed tests to work with new ukrdc sqla models and restrictions ([51b0172](https://github.com/renalreg/ukrdc-fastapi/commit/51b01721fc030bdf24c745a9179fa75be183db4f))

## [6.12.1](https://github.com/renalreg/ukrdc-fastapi/compare/v6.12.0...v6.12.1) (2026-10-29)


### Bug Fixes

* **deps:** bumped deps to support ukrdc-sqla update ([#1391](https://github.com/renalreg/ukrdc-fastapi/issues/1391)) ([d79b251](https://github.com/renalreg/ukrdc-fastapi/commit/d79b251ecad552064447e2c1ad431c061e13ecc9))
* **tests:** disabled tests temporarily ([#1393](https://github.com/renalreg/ukrdc-fastapi/issues/1393)) ([ca4903d](https://github.com/renalreg/ukrdc-fastapi/commit/ca4903de0860734913f12061c2e1361bb045f666))

## [6.12.0](https://github.com/renalreg/ukrdc-fastapi/compare/v6.11.2...v6.12.0) (2026-10-26)


### Features

* **UK-356:** filter errors and messages by program membership (PKB/RADAR) ([#1366](https://github.com/renalreg/ukrdc-fastapi/issues/1366)) ([d549ada](https://github.com/renalreg/ukrdc-fastapi/commit/d549adaaa63f7b01c0785fe18c0d315b8e25d9f2))

## [6.11.2](https://github.com/renalreg/ukrdc-fastapi/compare/v6.11.1...v6.11.2) (2026-10-21)


### Bug Fixes

* **1340:** Axios pin ([#1369](https://github.com/renalreg/ukrdc-fastapi/issues/1369)) ([d600882](https://github.com/renalreg/ukrdc-fastapi/commit/d60088220035bec74be4cd9310450b3d28c4f1e7))

## [6.11.1](https://github.com/renalreg/ukrdc-fastapi/compare/v6.11.0...v6.11.1) (2026-10-01)


### Bug Fixes

* **deps:** rollback sqlalchemy ([#1338](https://github.com/renalreg/ukrdc-fastapi/issues/1338)) ([abfcb56](https://github.com/renalreg/ukrdc-fastapi/commit/abfcb564196b3b7fcc7e40d88db01140a50fc1a2))

## [6.11.0](https://github.com/renalreg/ukrdc-fastapi/compare/v6.10.0...v6.11.0) (2026-09-29)


### Features

* **UK-355:** Show External Treatment Locations  ([#1316](https://github.com/renalreg/ukrdc-fastapi/issues/1316)) ([feafe97](https://github.com/renalreg/ukrdc-fastapi/commit/feafe97b5313fc5ff9d27438cc297ab696172f12))

## [6.10.0](https://github.com/renalreg/ukrdc-fastapi/compare/v6.9.1...v6.10.0) (2026-09-17)


### Features

* **UK-334:** Show interpretationcodes  ([#1306](https://github.com/renalreg/ukrdc-fastapi/issues/1306)) ([cb65d53](https://github.com/renalreg/ukrdc-fastapi/commit/cb65d537e88c36a069f884c10c5a1edaa42d6053))

## [6.9.1](https://github.com/renalreg/ukrdc-fastapi/compare/v6.9.0...v6.9.1) (2026-08-20)


### Bug Fixes

* **bump-ukrr-extract:** bumped ukrr-extract ([#1303](https://github.com/renalreg/ukrdc-fastapi/issues/1303)) ([bc5fc9b](https://github.com/renalreg/ukrdc-fastapi/commit/bc5fc9b9a27b3afad3dc2738c7e9bc7b7c5a346a))

## [6.9.0](https://github.com/renalreg/ukrdc-fastapi/compare/v6.8.2...v6.9.0) (2026-08-10)


### Features

* **UK-157:** UKRDC UI - Show Satellites ([4b89ee6](https://github.com/renalreg/ukrdc-fastapi/commit/4b89ee69962e32d0032d1273d164421b16298e94))


### Bug Fixes

* **logging:** logging is now used on the repeated task rather than printing ([1258f71](https://github.com/renalreg/ukrdc-fastapi/commit/1258f711227ed5c9725acd0e1c0fe394c311cea6))

## [6.8.2](https://github.com/renalreg/ukrdc-fastapi/compare/v6.8.1...v6.8.2) (2026-08-07)


### Bug Fixes

* **UK-150:** fixed facility cache fix ([4476649](https://github.com/renalreg/ukrdc-fastapi/commit/4476649a64a9123f467484cb4d2fe99eb27a3a63))

## [6.8.1](https://github.com/renalreg/ukrdc-fastapi/compare/v6.8.0...v6.8.1) (2026-08-06)


### Bug Fixes

* **UK-320:** broaden the warnings captured ([#1287](https://github.com/renalreg/ukrdc-fastapi/issues/1287)) ([160eadc](https://github.com/renalreg/ukrdc-fastapi/commit/160eadc7c2f1d97bafffa5d2232ef2c481d2555c))

## [6.8.0](https://github.com/renalreg/ukrdc-fastapi/compare/v6.7.2...v6.8.0) (2026-08-06)


### Features

* **deps:** bump ukrr-extract from 3.7.0 to 3.9.0 ([#1265](https://github.com/renalreg/ukrdc-fastapi/issues/1265)) ([8f8ae53](https://github.com/renalreg/ukrdc-fastapi/commit/8f8ae53dfbf96130ffb0d9a21b0f4427249e4da5))
* **UK-153:** FastAPI - Define Logging ([#1268](https://github.com/renalreg/ukrdc-fastapi/issues/1268)) ([467614e](https://github.com/renalreg/ukrdc-fastapi/commit/467614e53e144e7627042609ada02d8981ef7bf8))
* **UK-320:** FastAPI - Reduce ukrdc-stats logs ([#1280](https://github.com/renalreg/ukrdc-fastapi/issues/1280)) ([bcd9f7c](https://github.com/renalreg/ukrdc-fastapi/commit/bcd9f7cff08f8a584d15ff0a7f15ef2cbb09f0d0))
* **UK-57:** Support PKB message exclusions by sending extract ([551ffed](https://github.com/renalreg/ukrdc-fastapi/commit/551ffed46095e2bfc54989efa68b32d522031f5e))
* **UK-57:** Support PKB message exclusions by sending extract ([ce3a09b](https://github.com/renalreg/ukrdc-fastapi/commit/ce3a09ba5981dff25d28b1e83547a566ddf8d0c6))


### Bug Fixes

* **linting:** updated to use new ruff linting rules ([822617c](https://github.com/renalreg/ukrdc-fastapi/commit/822617c9982fadeec1b0609157923998e6573c21))
* **pydantic-v2:** updated pydantic models and attributes to use v2 versions ([8dd5959](https://github.com/renalreg/ukrdc-fastapi/commit/8dd59596a7d3e2b8b6d4e6fe0b4987e7f8cfd547))

## [6.7.2](https://github.com/renalreg/ukrdc-fastapi/compare/v6.7.1...v6.7.2) (2026-07-20)


### Bug Fixes

* **docker:** fixed docker ([23fc9e9](https://github.com/renalreg/ukrdc-fastapi/commit/23fc9e9ae26c1d7ea4d435288912619aa3097376))

## [6.7.1](https://github.com/renalreg/ukrdc-fastapi/compare/v6.7.0...v6.7.1) (2026-07-20)


### Bug Fixes

* **yml:** fixed yml ([f6547c9](https://github.com/renalreg/ukrdc-fastapi/commit/f6547c9e778f38aced34a02f5f1234fcee1394cc))

## [6.7.0](https://github.com/renalreg/ukrdc-fastapi/compare/v6.6.1...v6.7.0) (2026-07-20)


### Features

* **UK-108:** added quarterly extract api ([52fabaa](https://github.com/renalreg/ukrdc-fastapi/commit/52fabaaa7f7d6ed9622cd099bf6c0376614ec029))

## [6.6.1](https://github.com/renalreg/ukrdc-fastapi/compare/v6.6.0...v6.6.1) (2026-07-08)


### Bug Fixes

* **updated deps:** ([#1240](https://github.com/renalreg/ukrdc-fastapi/issues/1240)) ([fdae6e7](https://github.com/renalreg/ukrdc-fastapi/commit/fdae6e74ebcd0c06398681ae1b5cb3e2e81a3298))

## [6.6.0](https://github.com/renalreg/ukrdc-fastapi/compare/v6.5.1...v6.6.0) (2026-06-20)


### Features

* **UK-166:** FastAPI - Build Issue ([eb749db](https://github.com/renalreg/ukrdc-fastapi/commit/eb749db319b25a1c60ee7486a740817d5f7aa81c))
