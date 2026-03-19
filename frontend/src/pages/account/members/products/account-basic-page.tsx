import { Fragment } from 'react';
import { Container } from '@/components/common/container';
import { PageNavbar } from '@/pages/account/page-navbar';
import { Products } from './components';

export function AccountProductsPage() {
  return (
    <Fragment>
      <PageNavbar />
      <Container>
        <Products />
      </Container>
    </Fragment>
  );
}

export default AccountProductsPage;
